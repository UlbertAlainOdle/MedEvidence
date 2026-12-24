from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image,ImageFilter
base=Path(__file__).resolve().parents[1]/'samples'
rows=[('WBC','白细胞计数','6.25','10^9/L','3.5 - 9.5'),('Hb','血红蛋白','115','g/L','120 - 150'),('ALB','白蛋白','41.7','g/L','40 - 55'),('SCr','肌酐','0.85','mg/dL','0.5 - 1.1'),('CRP','C反应蛋白','<0.5','mg/L','0 - 5'),('TC','总胆固醇','6.4','mmol/L','3.1 - 5.2'),('HDL-C','高密度脂蛋白胆固醇','1.2','mmol/L','1 - 2'),('Na','钠','140','mmol/L','137 - 147')]
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 t=b.new_page(viewport={'width':1100,'height':760})
 t.set_content("""<meta charset=utf-8><style>body{font:22px Arial,'Microsoft YaHei';margin:36px;color:#17364b}h2{font-size:30px}table{border-collapse:collapse;width:100%}td{border-bottom:1px solid #ccd8de;padding:15px 8px}th{background:#e5f1f5;text-align:left;padding:12px}</style><h2>检验单识别测试　/　合成数据 · 非真实病例</h2><table><tr><th>项目</th><th>名称</th><th>结果</th><th>单位</th><th>参考区间</th></tr>"""+''.join('<tr>'+''.join('<td>'+s+'</td>' for s in row)+'</tr>' for row in rows)+'</table>')
 t.screenshot(path=str(base/'ocr.png'))
 t.pdf(path=str(base/'ocr.pdf'),width='1100px',height='760px',print_background=True)
 b.close()
