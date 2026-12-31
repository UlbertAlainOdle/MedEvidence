"""Loopback-only tabular import; recognition suggestions are not clinical decisions."""
import csv
import io
import math
import re
import statistics
import unicodedata
import zipfile

MAX_BYTES=2*1024*1024
MAX_ROWS=500
MAX_COLUMNS=260
MAX_HEADER_ROW=20
NUMERIC={'age','altitude','sbp','dbp','waist','uacr','ogtt'}
ENUM={
    'sex':{'F','M'}, 'Perianal':{'0','1'},
    **{k:{'yes','no'} for k in ('ifx','renal','hb','liver','bpRx','smoke','tgRx','hdlRx','proteinuria','exercise','lipidFasting','regionalCvd','regionalHisayama','regionalMets','regionalLipids')},
    'dm':{'no','treated','untreated'}, 'waistStandard':{'us','europid','asian'}, 'ldlMethod':{'direct','calculated'},
}
SPECIAL={'modules','checked','excluded','homeRegion','careRegion'}
CONTEXT={
    'age':('年龄（周岁）','年龄','年齢','采样年龄','采样时年龄','age at sampling','age years','age in years'),
    'sex':('性别','sex','生理性别','Gender'),
    'Perianal':('肛周皮赘','Perianal skin tags','perianal skin tag'),
    'altitude':('居住海拔','海拔'), 'sbp':('收缩压','systolic blood pressure'),
    'dbp':('舒张压','diastolic blood pressure'), 'waist':('腰围','WC','waist circumference'),
    'uacr':('尿白蛋白肌酐比','ACR','urine albumin creatinine ratio'), 'ogtt':('OGTT 2h','2h OGTT'),
    'bpRx':('降压治疗','antihypertensive treatment'), 'smoke':('当前吸烟','current smoker'),
    'dm':('糖尿病状态','diabetes status'), 'homeRegion':('长期生活地区','居住地区','residence region'),
    'careRegion':('肾病管理地区','长期肾病管理地区'), 'modules':('专项模块','module'),
    'checked':('已确认联合分析','研究 ID'),
}
LAB_ALIASES={
    'M0':('MONO#','MONO abs','absolute monocytes','单核细胞绝对值'),
    'Lyn0':('LYM#','LYMPH#','LYM abs','absolute lymphocytes','淋巴细胞绝对值'),
    'PLT0':('PLT','platelet count','platelets','血小板'),
    'HB0':('Hb','HGB','hemoglobin','haemoglobin'),
    'ESR0':('ESR','血沉'), 'CRP0':('CRP','C-reactive protein'),
    'GGT0':('GGT','γ-GT','gamma GT'), 'IBIL0':('IBIL','indirect bilirubin'),
    'DBIL0':('DBIL','direct bilirubin'), 'ALB0':('ALB','albumin'),
    'Ca0':('Ca','calcium'), 'Cr0':('Cr','SCr','creatinine','serum creatinine','血清肌酐'),
    'UA0':('UA','uric acid'), 'ast':('AST','GOT'), 'alt':('ALT','GPT'),
    'neu':('ANC','NEU#','absolute neutrophils','中性粒细胞绝对值'),
    'neup':('NEU%','中性粒细胞百分比'), 'lymp':('LYM%','淋巴细胞百分比'),
    'glu':('glucose','血糖'), 'tc':('total cholesterol','总胆固醇'),
    'hdl':('HDL-C','HDL cholesterol'), 'ldl':('LDL-C','LDL cholesterol'),
    'tg':('triglycerides','甘油三酯'),
}
CONTEXT_UNITS={'age':{'years','year','yr','y','岁','周岁','年'},'altitude':{'m','米'},
               'sbp':{'mmhg'},'dbp':{'mmhg'},'waist':{'cm','厘米'},'uacr':{'mg/g'},'ogtt':{'mmol/l'}}
FIXED_UNITS={'age':'周岁','altitude':'m','sbp':'mmHg','dbp':'mmHg','waist':'cm','uacr':'mg/g','ogtt':'mmol/L'}
class SheetReadError(ValueError):
    def __init__(self,message,sheets):
        super().__init__(message);self.sheets=sheets

OUTCOME_HEADERS={'result','outcome','label','target','response','outcomelabel','疗效结局','结局','标签'}
SEX_CODES={'0F1M':{'0':'F','1':'M'},'0M1F':{'0':'M','1':'F'},'1F2M':{'1':'F','2':'M'},'1M2F':{'1':'M','2':'F'}}
MISSING={'','na','n/a','nan','null','none','-','--','—','未检测','未测','缺失','无结果','不详','未知'}

def norm(x):
    # Keep percent and count symbols distinct, and preserve punctuation such as / and +.
    return re.sub(r'[\s_-]+','',unicodedata.normalize('NFKC',str(x)).strip().casefold())

def preserve_power(x):
    return re.sub(r'10([⁰¹²³⁴⁵⁶⁷⁸⁹]+)',lambda m:'10^'+unicodedata.normalize('NFKC',m.group(1)),str(x))

def unitnorm(x):
    u=unicodedata.normalize('NFKC',preserve_power(x)).casefold().replace('μ','u').replace('×','x')
    u=re.sub(r'\s+','',u)
    if re.fullmatch(r'x?10\^[0-9]+/l',u):u='10^'+re.search(r'10\^([0-9]+)/l',u).group(1)+'/l'
    return u

def _text(raw):
    if raw.startswith((b'\xff\xfe',b'\xfe\xff')):
        return raw.decode('utf-16')
    try:return raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        return raw.decode('gb18030')

def _read(raw,kind,sheet_index=0,header_row=1):
    if not raw or len(raw)>MAX_BYTES:raise ValueError('文件为空或超过 2 MB')
    if type(header_row) is not int or not 1<=header_row<=MAX_HEADER_ROW:raise ValueError('表头行须为 1–20')
    if kind in ('csv','tsv'):
        try:text=_text(raw)
        except UnicodeError:raise ValueError('无法识别文本编码，请另存 UTF-8 CSV')
        if '\x00' in text:raise ValueError('文本含不可识别字符，请另存 UTF-8 CSV')
        if sheet_index!=0:raise ValueError('CSV/TSV 只有一个表格')
        if kind=='tsv':delim='\t'
        else:
            sample='\n'.join(text.splitlines()[header_row-1:header_row+15])
            try:delim=csv.Sniffer().sniff(sample,delimiters=',\t;').delimiter
            except csv.Error:delim=','
        source=csv.reader(io.StringIO(text),delimiter=delim,strict=True)
        sheets=['文本表格']
    elif kind=='xlsx':
        from openpyxl import load_workbook
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if len(z.infolist())>1000 or sum(x.file_size for x in z.infolist())>20*1024*1024:
                raise ValueError('XLSX 解压后过大')
        book=load_workbook(io.BytesIO(raw),read_only=True,data_only=False,keep_links=False)
        try:
            sheets=book.sheetnames
            if not 0<=sheet_index<len(sheets):raise SheetReadError('工作表选择无效',sheets)
            sheet=book[sheets[sheet_index]]
            if (sheet.max_row or 0)>MAX_ROWS+MAX_HEADER_ROW or (sheet.max_column or 0)>MAX_COLUMNS:
                raise SheetReadError('工作表超过行列限制，请截取需评估区域或选择其他工作表',sheets)
            # Read on demand, no workbook formulas evaluated. Preserve formula as text for rejection.
            source=([None if c.value is None else ('='+str(c.value) if c.data_type=='f' else c.value) for c in row]
                    for row in sheet.iter_rows())
            try:return _collect(source,sheets,header_row)
            except ValueError as exc:raise SheetReadError(str(exc),sheets) from exc
        finally:book.close()
    else:raise ValueError('只支持 CSV、TSV 或 XLSX')
    return _collect(source,sheets,header_row)

def _collect(source,sheets,header_row):
    allrows=[]
    for row in source:
        if len(allrows)>=MAX_ROWS+header_row or len(row)>MAX_COLUMNS:raise ValueError('表格超过行列限制')
        allrows.append(list(row))
    if len(allrows)<header_row:raise ValueError('指定的表头行不存在')
    raw_header=allrows[header_row-1]
    rows=allrows[header_row:]
    # A blank or duplicate title is still indexable by its physical column.
    width=max([len(raw_header),*(len(row) for row in rows)],default=0)
    if not width:raise ValueError('缺少表头或数据')
    def filled(row,i):return i<len(row) and row[i] is not None and str(row[i]).strip()!=''
    while width and not filled(raw_header,width-1) and not any(filled(r,width-1) for r in rows):width-=1
    if not width:raise ValueError('缺少表头或数据')
    header=[str(raw_header[i]).strip()[:200] if filled(raw_header,i) else '' for i in range(width)]
    return header,rows,sheets

def targets(fields,labs,alternate):
    out={}
    for key in sorted(NUMERIC|set(ENUM)|SPECIAL):
        out[key]={'label':CONTEXT.get(key,(fields.get(key,{}).get('label') or key,))[0],'group':'资料与适用条件','units':[],'fixedUnit':FIXED_UNITS.get(key)}
    for key in labs:
        f=fields[key];u=f['unit_or_codes'];us=[u]
        if key in alternate and alternate[key][0]!=u:us.append(alternate[key][0])
        label=(f.get('abbr')+' · ' if f.get('abbr') else '')+(f.get('label') or key)
        out[key]={'label':label,'group':f.get('group') or '检验结果','units':us}
        for side,desc in [('lo:','参考下限'),('hi:','参考上限')]:
            out[side+key]={'label':label+' · '+desc,'group':'参考区间','units':[]}
    return out

def _alias_map(fields,labs):
    by={}
    def add(alias,key):
        if alias:by.setdefault(norm(alias),set()).add(key)
    for key in NUMERIC|set(ENUM)|SPECIAL:
        for alias in (key,*CONTEXT.get(key,())):add(alias,key)
        # Gender may be mapped to sex; numeric encoding must be explicitly selected.
        if key!='sex':add(fields.get(key,{}).get('label'),key)
    for key in labs:
        f=fields[key]
        for alias in (key,f.get('abbr'),f.get('label'),*LAB_ALIASES.get(key,())):add(alias,key)
    return by

def _suggest(header,by,choices):
    title=unicodedata.normalize('NFKC',preserve_power(header)).strip()
    if not title:return None,None,'空表头，请手动选择或跳过'
    if norm(title) in OUTCOME_HEADERS or norm(title) in {norm(x) for x in ('患者姓名','姓名','Name','Patient ID','PatientID','ID','身份证','住院号','病历号')}:
        return None,None,'身份列或未确认的历史编码，建议跳过或手动映射'
    # Prefer exact full-label match before interpreting a final parenthesis as units.
    direct=by.get(norm(title),set())
    suffix=None
    keytext=title
    if not direct:
        match=re.fullmatch(r'(.+?)\s*(?:\[([^\]]+)\]|\(([^)]+)\))',title)
        if match:keytext=match.group(1);suffix=match.group(2) or match.group(3)
    if keytext.lower().startswith(('lo:','hi:')):
        candidates=by.get(norm(keytext[3:]),set())
        candidates={keytext[:3].lower()+k for k in candidates if keytext[:3].lower()+k in choices}
    else:candidates=direct or by.get(norm(keytext),set())
    if candidates=={'HB0','hb'}:
        # Canonical hb is the existing yes/no applicability flag. Clinical Hb
        # with an explicit unit or conventional capitalization is the lab result.
        if suffix and any(unitnorm(suffix)==unitnorm(u) for u in choices['HB0']['units']):candidates={'HB0'}
        elif not suffix and title in ('Hb','HB'):candidates={'HB0'}
        elif not suffix and title=='hb':candidates={'hb'}
    if len(candidates)!=1:return None,None,'无法唯一识别，请手动选择或跳过'
    key=next(iter(candidates))
    allowed=choices[key]['units']
    if allowed:
        unit=next((u for u in allowed if suffix and unitnorm(u)==unitnorm(suffix)),None)
        return key,unit,'已识别字段和单位' if unit else '已识别字段，单位需手动确认'
    if suffix:
        if key.startswith(('lo:','hi:')):
            return key,None,'参考区间与结果列单位一致（需要复核）'
        if unitnorm(suffix) not in CONTEXT_UNITS.get(key,set()):
            return None,None,'资料列单位未确认，请手动核对或跳过'
    return key,None,'已识别字段'

# Deliberately conservative scale windows, NOT reference intervals or clinical limits.
# Based on common adult magnitudes; see docs/upgrade-v0162.md for sources and limitations.
# CRP is intentionally excluded: inflammation can span orders of magnitude.
UNIT_SCALE={'HB0':('g/L',80,200),'ALB0':('g/L',20,60),'Cr0':('µmol/L',30,200)}

def _unit_hint(rows,index,key,choices,alternate,declared,unit):
    values=[];missing=invalid=0
    for row in rows:
        # Blank spacer rows in the file are not patients.
        if not any(x is not None and str(x).strip() for x in row):continue
        x=row[index] if index<len(row) else None
        raw=unicodedata.normalize('NFKC',str(x)).strip() if x is not None else ''
        if raw.casefold() in MISSING:
            missing+=1;continue
        try:
            if isinstance(x,bool):raise ValueError
            v=float(raw)
            if not math.isfinite(v) or not 0<=v<=1e7:raise ValueError
        except (ValueError,TypeError,OverflowError):
            invalid+=1;continue
        values.append(v)
    hint={'candidate':None,'count':len(values),'missing':missing,'invalid':invalid,
          'min':min(values) if values else None,'median':statistics.median(values) if values else None,
          'max':max(values) if values else None}
    def result(status,message,candidate=None):
        return dict(hint,status=status,message=message,candidate=candidate)
    if declared and not unit:
        return result('unsupported','表头声明的单位未受支持，请核对或跳过；不推测替代单位。')
    allowed=choices[key]['units'];scale=UNIT_SCALE.get(key)
    if not scale or len(allowed)!=2 or allowed[0]!=scale[0] or key not in alternate or alternate[key][0]!=allowed[1]:
        if declared:return result('declared','使用表头明确声明的单位；仍需核对原始记录。')
        return result('manual','仅支持的系统单位不代表原始单位。请核对后选择或跳过。' if len(allowed)==1 else '数值量级无法可靠区分单位（如 CRP），请核对后手动选择。')
    if len(values)<3 or invalid or any(v<=0 for v in values):
        return result('declared' if declared else 'manual','有效正数不足 3 个、存在零值或异常单元格，无法提供数值候选。')
    _,lo,hi=scale
    factor=float(alternate[key][1])
    # Require every numeric observation to support a single scale, with none
    # supporting the competing scale. Do not average away outliers or mixed units.
    supports=[[lo<=v*f<=hi for v in values] for f in (1.0,factor)]
    candidates=[allowed[i] for i in range(2) if all(supports[i]) and not any(supports[1-i])]
    if len(candidates)!=1:
        return result('declared' if declared else 'manual','数值量级重叠、分散或超出提示窗口；可能为真实异常值，不能推断单位。')
    candidate=candidates[0]
    if declared:
        if candidate!=unit:
            return result('conflict','表头声明 '+unit+'，数值量级更接近 '+candidate+'；可能为真实异常值，必须人工核对，不自动覆盖。',candidate)
        return result('declared','表头声明与数值量级提示一致；仍须核对实际单位。')
    return result('candidate','数值量级候选：'+candidate+'（非单位证明，请核对原始记录）',candidate)

def inspect(raw,kind,fields,labs,alternate,sheet_index=0,header_row=1):
    try:header,rows,sheets=_read(raw,kind,sheet_index,header_row)
    except SheetReadError as exc:
        return {'columns':[],'targets':{},'sheets':exc.sheets,'sheet':sheet_index,'headerRow':header_row,'rowCount':0,'sheetError':str(exc)}
    choices=targets(fields,labs,alternate);by=_alias_map(fields,labs)
    cols=[]
    for i,h in enumerate(header):
        key,unit,note=_suggest(h,by,choices)
        if h.strip()=='hb' and key=='hb' and 'HB0' in choices:
            examples=[str(r[i]).strip() for r in rows[:5] if i<len(r) and r[i] is not None and str(r[i]).strip()]
            if examples and all(re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',v) for v in examples):
                key,unit,note='HB0',None,'数值列可能为 Hb，须人工确认字段与单位'
        samples=[]
        # The preview stays on the loopback browser. Do not return raw identity/unknown values.
        if key:
            for row in rows[:5]:
                if i<len(row) and row[i] is not None and str(row[i]).strip():
                    samples.append(str(row[i])[:60])
                    if len(samples)==3:break
        lab_header=unicodedata.normalize('NFKC',preserve_power(h))
        declared=bool(key and choices[key]['units'] and re.search(r'\[[^\]]+\]$|\([^)]+\)$',lab_header) and not by.get(norm(lab_header)))
        hint=_unit_hint(rows,i,key,choices,alternate,declared,unit) if key and choices[key]['units'] else None
        if hint and hint['status']=='conflict':
            # Keep the source declaration in the message, but require a manual choice.
            unit=None
        cols.append({'index':i,'header':h,'target':key,'unit':unit,'note':note,'samples':samples,'declaredUnit':declared,'unitHint':hint,
                     'protected':norm(h) in OUTCOME_HEADERS})
    counts={}
    for c in cols:
        if c['target']:counts[c['target']]=counts.get(c['target'],0)+1
    for c in cols:
        if c['target'] and counts[c['target']]>1:
            c.update(target=None,unit=None,unitHint=None,note='多个原始列匹配同一字段，请手动选择一个')
    return {'columns':cols,'targets':choices,'sheets':sheets,'sheet':sheet_index,'headerRow':header_row,
            'rowCount':sum(any(x is not None and str(x).strip() for x in row) for row in rows)}

def _mappings(header,choices,by,mapping):
    if mapping is None:
        mapping=[]
        for h in header:
            key,unit,_=_suggest(h,by,choices)
            if not key or (choices[key]['units'] and not unit):raise ValueError('不支持的列或缺少明确单位：'+h[:100])
            mapping.append([key,unit])
    if not isinstance(mapping,list) or len(mapping)!=len(header):raise ValueError('字段映射与原始列数不一致')
    names=[];units={};seen=set();encodings={}
    for title,item in zip(header,mapping):
        if item is None:names.append(None);continue
        if not isinstance(item,list) or len(item) not in (2,3) or not isinstance(item[0],str) or item[0] not in choices:
            raise ValueError('字段映射无效')
        if norm(title) in OUTCOME_HEADERS:raise ValueError('结局标签不得作为检测输入')
        key,unit=item[:2]
        if len(item)==3:
            if key!='sex' or not isinstance(item[2],str) or item[2] not in SEX_CODES:raise ValueError('性别编码映射无效')
            encodings[key]=SEX_CODES[item[2]]
        if key in seen:raise ValueError('同一字段不能映射多次：'+key)
        seen.add(key);names.append(key)
        allowed=choices[key]['units']
        if allowed:
            if unit not in allowed:raise ValueError('请确认明确单位：'+key)
            units[key]=unit
        elif unit is not None:raise ValueError('此字段不接受独立单位：'+key)
    for title,key in zip(header,names):
        if key and key.startswith(('lo:','hi:')):
            if key[3:] not in units:raise ValueError('参考区间须与已映射结果列同单位：'+key)
            suffix=re.search(r'\[([^\]]+)\]$|\(([^)]+)\)$',unicodedata.normalize('NFKC',preserve_power(title)))
            if suffix and unitnorm(suffix.group(1) or suffix.group(2))!=unitnorm(units[key[3:]]):raise ValueError('参考区间与结果列原始单位不一致，请核对或跳过：'+key)
    if not units:raise ValueError('至少需要映射一项检验结果列')
    return names,units,encodings

def _cell(key,value,d,ranges,units,rule_ids,region_ids,encodings=None):
    if key is None or value is None:return
    if isinstance(value,bool):raise ValueError(key+' 不接受布尔单元格')
    s=unicodedata.normalize('NFKC',str(value)).strip()
    if s.casefold() in MISSING:return
    if s.startswith('='):raise ValueError(key+' 含公式，请粘贴已核实的数值')
    if key in units or key in NUMERIC or key.startswith(('lo:','hi:')):
        try:v=float(s)
        except ValueError:raise ValueError(key+' 不是明确数值')
        if not math.isfinite(v) or v<0 or v>1e7:raise ValueError(key+' 数值无效')
        if key=='age':
            if not v.is_integer() or not 1<=v<=120:raise ValueError('年龄必须为1–120整数')
            v=int(v)
        if key.startswith(('lo:','hi:')):
            flag,k=key.split(':',1);ranges.setdefault(k,[None,None])[flag=='hi']=v
        else:d[key]=v
    elif key in ENUM:
        if key=='sex':
            if encodings and key in encodings:
                code=s[:-2] if s.endswith('.0') else s
                s=encodings[key].get(code,s)
            s={'f':'F','female':'F','女':'F','m':'M','male':'M','男':'M'}.get(s.casefold(),s)
            if s not in ENUM[key]:raise ValueError('sex 编码未确认；仅接受 F/M、Female/Male、女/男，不猜测 0/1')
        elif ENUM[key]=={'yes','no'}:s={'是':'yes','否':'no'}.get(s,s.casefold())
        else:s=s.casefold()
        if key=='Perianal' and s in ('0.0','1.0'):s=s[0]
        if s not in ENUM[key]:raise ValueError(key+' 编码无效')
        d[key]=s
    elif key in ('homeRegion','careRegion'):
        s=s.casefold()
        if s not in region_ids:raise ValueError(key+' 地区代码无效')
        d[key]=s
    elif key=='modules':
        v=[x.strip().upper() for x in s.split('|')]
        if len(v)!=len(set(v)) or not set(v)<=set('IKLHR'):raise ValueError('modules 编码无效')
        d[key]=v
    elif key in ('checked','excluded'):
        v=[x.strip().upper() for x in s.split('|')]
        if len(v)!=len(set(v)) or not set(v)<=rule_ids:raise ValueError(key+' 研究 ID 无效')
        d[key]=v

def parse(raw,kind,fields,labs,alternate,rule_ids,region_ids,mapping=None,sheet_index=0,header_row=1,drop_invalid=False):
    header,source,_=_read(raw,kind,sheet_index,header_row)
    names,units,encodings=_mappings(header,targets(fields,labs,alternate),_alias_map(fields,labs),mapping)
    rows=[]
    for number,row in enumerate(source,header_row+1):
        if not any(x is not None and str(x).strip() for x in row):continue
        d={};ranges={};issues=[]
        try:
            for i,(key,value) in enumerate(zip(names,row)):
                try:_cell(key,value,d,ranges,units,rule_ids,region_ids,encodings)
                except ValueError as exc:
                    # Never fall back to standard R from invalid requested module or gates, and
                    # never silently discard invalid region or measurement units.
                    if not drop_invalid or key in SPECIAL or key in ENUM:raise
                    issues.append('第 '+str(i+1)+' 列 '+str(exc)+'，按用户选择标记缺失')
            if not any(k in d for k in units):raise ValueError('未录入检验结果')
            for k,(lo,hi) in list(ranges.items()):
                if k not in d:
                    if not drop_invalid:raise ValueError(k+' 参考区间无对应有效结果')
                    del ranges[k];issues.append(k+' 无有效结果，未采用对应区间')
                elif lo is not None and hi is not None and lo>=hi:raise ValueError(k+' 参考区间无效')
            if 'sbp' in d and 'dbp' in d and d['dbp']>=d['sbp']:raise ValueError('DBP 必须低于 SBP')
            declared={key:key in d for key in ('modules','checked','excluded')}
            active=d.pop('modules',['R']);checked=d.pop('checked',[]);excluded=d.pop('excluded',[])
            rows.append({'row':number,'issues':issues,'declared':declared,'payload':{'data':d,'units':{k:u for k,u in units.items() if k in d},'ranges':ranges,'modules':active,'checked':checked,'excluded':excluded,'confirmed':False,'reviewed':False}})
        except ValueError as exc:rows.append({'row':number,'error':str(exc),'issues':issues})
    if not rows:raise ValueError('没有数据行')
    return rows
