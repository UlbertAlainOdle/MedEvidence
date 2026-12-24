import requests,re,concurrent.futures as cf,xml.etree.ElementTree as E,zipfile,io
def query(i):
 try:
  url='https://www.ebi.ac.uk/europepmc/webservices/rest/PMC'+i+'/'
  root=E.fromstring(requests.get(url+'fullTextXML',timeout=25).content)
  info=[' '.join(''.join(x.itertext()).split()) for x in root.iter() if x.tag in ['p','supplementary-material','aff','article-title']]
  data=[x[:300] for x in info if re.search('corresponding author|reasonable request|available on|available from|data sharing|^Additional file|^Supplementary (?:Data|Table)|raw data|data availability|^Table S|data are not|data can be|deidentified|de-identified',x,re.I)]
  print(i,info[0],next((x[:110] for x in info if 'Hospital' in x),''),data[-7:],flush=True)
  if i in ('9088028','12481795','12323318','10821711','12759050'):
   r=requests.get(url+'supplementaryFiles',timeout=38)
   z=zipfile.ZipFile(io.BytesIO(r.content))
   for f in z.namelist():
    if f.endswith('.xlsx'):
     w=zipfile.ZipFile(io.BytesIO(z.read(f)))
     ss=w.read('xl/sharedStrings.xml').decode(errors='ignore') if 'xl/sharedStrings.xml' in w.namelist() else ''
     print(i,f,[k for k in ['perianal','uric acid','bilirubin','creatinine','ESR','CRP','albumin','platelet','hemoglobin','infliximab'] if k.lower() in ss.lower()], [w.read(g).count(b'<row ') for g in w.namelist() if re.search('worksheets/sheet[0-9]+.xml',g)][:8],flush=True)
    elif f.endswith('.zip'):print(i,zipfile.ZipFile(io.BytesIO(z.read(f))).namelist()[:5])
 except Exception as e:print(i,str(e)[:90],flush=True)
with cf.ThreadPoolExecutor(4) as p:list(p.map(query,'9088028 12481795 12323318 10821711 12759050 11452419 11678755 8666701 12211268 11001594 9254140 12175088 12634346'.split()))
