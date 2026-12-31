"""Synthetic coordinate controls. Deliberately use identical units in adjacent rows."""
from scan_suite import fields,labs,ALTERNATE
from scan_alignment_trial import parse_aligned

def fixture(header,body):
    def box(x,y,text,slope):
        y+=slope*(x+20-500)
        return ([[x,y-10],[x+40,y-10],[x+40,y+10],[x,y+10]],text,.99)
    columns=[(40,'项目'),(540,'结果'),(630,'单位'),(700,'参考区间')]
    data=[box(x,65,t,header) for x,t in columns]
    for i,key in enumerate(['ALT','AST','GGT','ALP','LDH']):
        for (x,_),text in zip(columns,[key,str(15+i),'U/L','5 - 45']):
            data.append(box(x,150+i*30,text,body))
    return data

def check():
    for head,body in [(.02,.02),(-.02,-.02),(.06,.06),(-.06,-.06),(.06,0),(-.06,0),(0,0)]:
        rows,slope=parse_aligned(fixture(head,body),fields,labs,ALTERNATE,400,1000)
        got={r['key']:r['value'] for r in rows if not r['warnings']}
        print(head,body,slope,got)
        expected=dict(alt='15',ast='16',GGT0='17',alp='18',ldh='19')
        assert all(expected[k]==v for k,v in got.items())
        if head==body and abs(head)<.05:assert got==expected
        else:assert not slope and not got
if __name__=='__main__':check()
