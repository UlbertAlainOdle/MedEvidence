import requests,concurrent.futures as cf,io,zipfile,xml.etree.ElementTree as ET,re
def inspect(arg):
 i,name=arg
 for url in [f'https://pmc-oa-opendata.s3.amazonaws.com/{i}.1/{name}',f'https://static-content.springer-cdn.net/esm/art%3A10.1186%2Fs12876-022-02304-y/MediaObjects/{name}']:
  if 'springer' in url and i!='PMC9088028':continue
  try:
   r=requests.get(url,timeout=15)
   if not r.content.startswith(b'PK'):print(i,r.status_code,name,flush=True);continue
   z=zipfile.ZipFile(io.BytesIO(r.content))
   ss=[''.join(t.itertext()) for t in ET.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
   for f in z.namelist():
    if re.fullmatch('xl/worksheets/sheet[0-9]+.xml',f):
     root=ET.fromstring(z.read(f))
     rows=root.findall('.//{*}row')
     if not rows:continue
     hdr=[ss[int(x.findtext('{*}v'))] if x.get('t')=='s' else '' for x in rows[0].findall('{*}c')]
     print(i,name,f,len(rows),str(hdr)[:420],flush=True)
   return
  except Exception as e:print(i,str(e)[:70],flush=True)
args=[(p[0],f) for line in open('screen_xml.tsv',encoding='utf8') if (p:=line.split('\t')) and p[0] in ('PMC9088028','PMC12481795','PMC12323318','PMC10821711') for f in p[1].split() if f.endswith('.xlsx')]
with cf.ThreadPoolExecutor(4) as pool:list(pool.map(inspect,args))

