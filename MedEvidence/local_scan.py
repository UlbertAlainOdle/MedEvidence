"""Single-page, memory-only OCR. Candidates never enter the evaluator here."""
from pathlib import Path
from functools import lru_cache
from io import BytesIO
import base64,sys,re,unicodedata
from collections import Counter
from PIL import Image,ImageOps
import numpy as np
import cv2

sys.path.insert(0,str(Path(__file__).resolve().parent/'.ocr'))
@lru_cache(maxsize=1)
def engine():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR(intra_op_num_threads=3,inter_op_num_threads=1)

def decode(raw,page):
    if raw.startswith(b'%PDF-'):
        import pypdfium2
        with pypdfium2.PdfDocument(raw) as doc:
            n=len(doc)
            if not 1<=page<=n: raise ValueError
            pg=doc[page-1]
            try:
                w,h=pg.get_size()
                if min(w,h)<=0 or max(w,h)/min(w,h)>8: raise ValueError
                return pg.render(scale=min(2.5,2000/max(w,h))).to_pil().convert('RGB'),n
            finally: pg.close()
    with Image.open(BytesIO(raw),formats=['JPEG','PNG']) as src:
        if page!=1 or src.width*src.height>22000000 or getattr(src,'n_frames',1)!=1: raise ValueError
        img=ImageOps.exif_transpose(src).convert('RGBA')
        bg=Image.new('RGB',img.size,'white')
        bg.paste(img,mask=img.getchannel('A'))
        bg.thumbnail((2000,2000))
        return bg,1

def norm(s):
    return unicodedata.normalize('NFKC',s).replace(' ','').replace('μ','u').upper()

ALIASES=dict(M0='MONO#',Lyn0='LYM#',PLT0='PLT',HB0='Hb',ESR0='ESR',CRP0='CRP',
             GGT0='GGT',IBIL0='IBIL',DBIL0='DBIL',ALB0='ALB',Ca0='Ca',Cr0='SCr',UA0='UA',ast='AST',alt='ALT')
def parse(boxes,fields,labs,alternate,height):
    aliases={'HGB':'HB0','CREA':'Cr0','CR':'Cr0','NEU#':'neu','LYMPH#':'Lyn0','血清肌酐':'Cr0','肌酐':'Cr0'}
    for k in labs:
        for a in (fields[k].get('abbr') or ALIASES.get(k),fields[k]['label']):
            if a: aliases[norm(a)]=k
    groups=[]
    for box,t,c in boxes:
        xx,yy=zip(*box)
        x,y,h=min(xx),sum(yy)/4,max(yy)-min(yy)
        groups.append((y,x,h,t.strip(),float(c)))
    lines=[]
    for v in sorted(groups):
        if not lines or abs(lines[-1][0][0]-v[0])>.5*min(lines[-1][0][2],v[2]):
            lines.append([])
        lines[-1].append(v)
    rows=[]
    header=None
    for line in lines:
        line.sort(key=lambda v:v[1])
        texts=[v[3] for v in line]
        cols=[norm(t) for t in texts]
        if any(t in ('结果','检测结果','检验结果','RESULT') for t in cols) and any(t in ('单位','UNIT') for t in cols):
            header={key:next((v[1] for v in line if norm(v[3]) in choices),None) for key,choices in
                    [('value',('结果','检测结果','检验结果','RESULT')),('unit',('单位','UNIT')),('ref',('参考范围','参考区间','参考值','REFERENCE'))]}
            continue
        keys={aliases[t] for t in cols if t in aliases}
        if len(keys)!=1: continue
        k=keys.pop()
        warnings=[]
        native=fields[k]['unit_or_codes']
        options=[native]+([alternate[k][0]] if k in alternate else [])
        units={norm(u):u for u in options}
        vals=[v for v in line if re.fullmatch(r'[0-9]+(?:[.][0-9]+)?',v[3])]
        matches=[v for v in line if norm(v[3]) in units]
        if any(re.search('[<>＜＞≤≥]',t) for t in texts):
            warnings.append('含限定符，不能取等号')
        if len(vals)!=1: warnings.append('结果缺失或多列数值')
        if len(matches)!=1: warnings.append('单位未核实或不匹配')
        if not header: warnings.append('未定位结果列和单位列')
        elif len(vals)==len(matches)==1:
            for key,v in [('value',vals[0]),('unit',matches[0])]:
                nearest=min((abs(v[1]-x),col) for col,x in header.items() if x is not None)
                if nearest[1]!=key or nearest[0]>max(2*v[2],.45*abs(header['unit']-header['value'])):
                    warnings.append('列对齐存疑')
            if abs(vals[0][0]-matches[0][0])>.32*vals[0][2]:warnings.append('行对齐存疑')
        if any(v[4]<.92 for v in line if norm(v[3]) in aliases or v in vals or v in matches):
            warnings.append('识别质量不足')
        if any(t in ('-','+','±','−','.') or re.match(r'^[-−+][0-9]',t) for t in cols):
            warnings.append('符号存疑')
        rows.append(dict(key=k,value=vals[0][3] if len(vals)==1 else '',
            unit=units.get(norm(matches[0][3])) if len(matches)==1 else None,
            top=max(0,min(v[0]-v[2]*.75 for v in line)/height),
            bottom=min(1,max(v[0]+v[2]*.75 for v in line)/height),warnings=warnings))
    counts=Counter(row['key'] for row in rows)
    for row in rows:
        if counts[row['key']]>1:row['warnings'].append('同项重复')
        if row['warnings']:row['value']=''
    return rows

def recognize(raw,page,fields,labs,alternate):
    image,n=decode(raw,page)
    arr=cv2.cvtColor(np.array(image),cv2.COLOR_RGB2BGR)
    gray=cv2.cvtColor(arr,cv2.COLOR_BGR2GRAY)
    sharp=cv2.Laplacian(gray,cv2.CV_64F).var()
    issue=''
    rows=[]
    if min(image.size)<320 or sharp<28:
        issue='页面过小、模糊或对比不足。请重新拍摄或根据清晰原单手工录入。'
    else:
        boxes,_=engine()(arr)
        rows=parse(boxes or [],fields,labs,alternate,image.height)
        if not rows:issue='未找到可匹配的项目行。请检查方向、表头与清晰度。'
    buf=BytesIO()
    image.save(buf,'JPEG',quality=94)
    return dict(page=page,pages=n,issue=issue,rows=rows,preview=base64.b64encode(buf.getvalue()).decode('ascii'))

