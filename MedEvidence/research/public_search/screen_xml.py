import requests, concurrent.futures as cf,re,xml.etree.ElementTree as E
def read(i):
 try:
  r=requests.get('https://www.ebi.ac.uk/europepmc/webservices/rest/'+i+'/fullTextXML',timeout=22)
  root=E.fromstring(r.content)
  links=set(v for x in root.iter() for k,v in x.attrib.items() if 'href' in k and re.search(r'\.(?:xlsx?|csv|zip|docx?|sav|tsv|rar)$|zenodo|figshare|dryad|github',v,re.I))
  avail=[''.join(x.itertext())[:240] for x in root.iter('p') if re.search('data.{0,55}(available|request|included|shared)|reasonable request', ''.join(x.itertext()),re.I)]
  full=' '.join(root.itertext()).lower()
  return i+'\t'+' '.join(links)+'\t'+' / '.join(avail[-2:])+'\t'+','.join(w for w in ['skin tag','uric acid','bilirubin','week 52','52 weeks','one year','1 year','52-week','absence of ulcers'] if w in full)
 except Exception as ex:return i+'\tERROR '+str(ex)[:43]
ids=[l.split('\t')[0] for l in open('screen_epmc.tsv',encoding='utf8')]+['PMC12211268']
with cf.ThreadPoolExecutor(5) as pool,open('screen_xml.tsv','w',encoding='utf8') as f:
 for line in pool.map(read,ids):print(line,file=f,flush=True)

