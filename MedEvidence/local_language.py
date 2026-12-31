"""Optional local language worker. No patient text, network client or model downloader."""
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time

TOPICS = {
    'labs': ('参考区间', '参考区间用于对照这次检验的数值。', '这次检验采用的参考区间是怎么确定的？', '哪些项目需要再核对原始检验单？'),
    'ifx': ('黏膜愈合', '模型估计的是治疗后肠道黏膜愈合的可能性。', '怎样理解模型给出的黏膜愈合可能性？', '实际的黏膜愈合情况要怎样确认？'),
    'renal': ('肾脏', '这项估算反映肾脏过滤血液的能力。', '这次估算怎样反映肾脏的过滤能力？', '需要结合哪些既往检查来理解这次结果？'),
    'hb': ('血红蛋白', '这项分级是把血红蛋白的检测结果与适用标准作比较。', '我的血红蛋白结果采用了什么比较标准？', '哪些情况会影响对这次结果的理解？'),
    'liver': ('肝纤维化', '这项计算用于初步筛查肝纤维化风险。', '怎样理解这次肝纤维化筛查的结果？', '还有哪些资料能帮助解释这次筛查？'),
}
# Codes come from existing result branches. Never reclassify a rounded display value.
BRANCHES = {
    'ifx': {'above':'预测的黏膜愈合概率达到主模型分类阈值','below':'预测的黏膜愈合概率低于主模型分类阈值'},
    'renal': {k:'肾脏过滤能力的估算结果'+v for k,v in {
        'G1':'正常或偏高','G2':'轻度降低','G3a':'轻至中度降低','G3b':'中至重度降低',
        'G4':'重度降低','G5':'处于肾衰竭数值范围'}.items()},
    'hb': {'not_below_cutoff':'血红蛋白未低于本次采用的标准切点',
           **{k:'血红蛋白处于'+v+'贫血范围' for k,v in [('mild','轻度'),('moderate','中度'),('severe','重度')]}},
    'liver': {'low':'肝纤维化初筛属于低风险分支','secondary':'肝纤维化初筛提示需要二级评估',
              'review_high':'肝纤维化初筛提示风险较高，需要复核'},
}
LIMITS = {
    'ifx':'这是对第 52 周黏膜愈合的模型估计，实际情况仍需通过内镜确认。',
    'renal':'一次估算不能说明这种情况持续了多久。',
    'hb':'这项分级无法单独说明检测结果的原因。',
    'liver':'初筛结果不能单独确定是否存在肝纤维化。',
}


def model_source(topic, branch):
    # One renal category cannot establish a trend.
    if topic=='renal':
        return TOPICS[topic][1]+LIMITS[topic]
    return explanation(topic,branch)


def explanation(topic, branch):
    return BRANCHES[topic][branch]+'。'+LIMITS[topic]


MODEL_NAME = 'Qwen3 4B Instruct 2507'
LOCK = threading.Lock()
TIMEOUT = 60
# Design and mock tests only. A local file must never activate the larger model.
LARGE_DEPLOYED = False
CUDA_DIR = Path(__file__).resolve().parent/'.cuda-0.3.22'


def cuda_available():
    return os.getenv('MEDEVIDENCE_CPU_ONLY')!='1' and (CUDA_DIR/'llama_cpp/lib/ggml-cuda.dll').is_file()


def weights(large=False):
    """Resolve local GGUF data only; never execute Ollama templates or start a server."""
    configured = os.getenv('MEDEVIDENCE_QWEN_GGUF')
    if large:
        if not LARGE_DEPLOYED:
            raise ValueError('14B 未部署')
        path=Path(os.getenv('MEDEVIDENCE_QWEN14_GGUF') or Path(__file__).resolve().parent/'models/Qwen3-14B-Q6_K.gguf')
    elif configured:
        path = Path(configured)
    else:
        root = Path(os.getenv('OLLAMA_MODELS') or Path.home()/'.ollama/models')
        if not root.is_absolute() or str(root).startswith(('\\\\','//')):
            raise ValueError
        manifest = root/'manifests/registry.ollama.ai/library/qwen3/4b-instruct'
        layers = json.loads(manifest.read_text(encoding='utf8'))['layers']
        layer = next(v for v in layers if v['mediaType']=='application/vnd.ollama.image.model')
        digest = layer['digest']
        if not re.fullmatch(r'sha256:[0-9a-f]{64}', digest):
            raise ValueError
        path = root/'blobs'/digest.replace(':','-')
        if path.stat().st_size != layer['size']:
            raise ValueError
    if not path.is_absolute() or str(path).startswith(('\\\\','//')) or not path.is_file():
        raise ValueError
    with path.open('rb') as f:
        if f.read(4)!=b'GGUF':
            raise ValueError
    return path


def status(large=False):
    if large and not LARGE_DEPLOYED:
        return '14B 未部署，使用本地规则和固定文案'
    if getattr(sys,'frozen',False):
        return '当前独立包未包含语言模型运行环境'
    try:
        if not cuda_available() and importlib.util.find_spec('llama_cpp') is None:
            return '本机未安装 llama-cpp-python'
        weights(large)
    except (OSError, ValueError, TypeError, KeyError, StopIteration, ImportError):
        return '未配置可用的本地 14B 权重' if large else '未找到可用的本地 Qwen3 4B Instruct 权重'
    return ''


def validate(topic, text):
    lines=[s.strip() for s in text.splitlines() if s.strip()]
    if len(lines)!=2 or len(set(lines))!=2 or TOPICS[topic][0] not in ''.join(lines):
        raise ValueError
    for line in lines:
        if not re.fullmatch(r'[\u4e00-\u9fff，、]{6,55}？',line):
            raise ValueError
        if re.search('处方|用药|停药|换药|剂量|服用|确诊|建议|必须|肯定|保证|一定|文献|指南|百分之|治愈|恶化|手术|药物',line):
            raise ValueError
    return lines


def generate(topic, branch=None):
    """Use short-lived workers and retry GPU startup failures on CPU."""
    fallback=dict(mode='template',questions=list(TOPICS[topic][2:]))
    if branch is not None:
        fallback['summary']=explanation(topic,branch)
        fallback['questions'][0]=BRANCHES[topic][branch]+'，这对我意味着什么？'
    reason=status()
    if reason:
        return dict(fallback,reason=reason)
    if not LOCK.acquire(blocking=False):
        return dict(fallback,reason='本机模型正在生成其他草稿')
    try:
        text,label,seconds=run_worker([topic,branch])
        if branch is not None:
            if TOPICS[topic][0] not in text or re.search('肾衰竭|下降|降低|偏高|严重|重度|轻度|达到|低于|正常|风险较高|低风险',text):
                raise ValueError
            if '哪些' in text and text.endswith('吗？'):
                text=text[:-2]+'？'
            text=fallback['questions'][0]+'\n'+text
        lines=validate(topic,text)
        return dict(fallback,mode='local',questions=lines,seconds=seconds,device=label)
    except subprocess.TimeoutExpired:
        return dict(fallback,reason='推理超时')
    except (OSError, subprocess.SubprocessError, KeyError, ValueError, TypeError, AttributeError):
        return dict(fallback,reason='模型加载失败或输出未通过格式检查')
    finally:
        LOCK.release()


def run_worker(payload):
    if isinstance(payload,dict) and not LARGE_DEPLOYED:
        raise ValueError("14B 未部署")
    start=time.monotonic()
    devices=['gpu','cpu'] if cuda_available() else ['cpu']
    for device in devices:
        try:
            proc=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--worker',device],
                input=json.dumps(payload).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                check=True,timeout=35 if device=='gpu' else max(1,TIMEOUT-(time.monotonic()-start)),
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if device=='gpu' and not re.search(rb'offloaded [1-9][0-9]*/[0-9]+ layers to GPU',proc.stderr):
                continue
            break
        except (subprocess.SubprocessError,OSError):
            if device=='cpu':
                raise
    label='GPU · CUDA' if device=='gpu' else ('CPU 回退' if len(devices)>1 else 'CPU')
    return json.loads(proc.stdout)['text'],label,round(time.monotonic()-start,1)


def patient_draft(codes):
    # All numerical results and classifications remain outside generated prose.
    base={key:TOPICS[key][1] for key in codes}
    questions={key:TOPICS[key][3] for key in codes}
    reason=status(True)
    if reason or not LOCK.acquire(blocking=False):
        return dict(mode='template',notes=base,questions=questions,reason=reason or '本机模型忙')
    try:
        text,device,seconds=run_worker(codes)
        notes=json.loads(text)
        if not isinstance(notes,dict) or set(notes)!=set(codes):
            raise ValueError
        generated={}
        for key,text in notes.items():
            if not isinstance(text,str) or text.count('。')!=1:
                raise ValueError
            line,question=text.split('。')
            line+='。'
            if (not re.fullmatch(r'[一-鿿，、]{6,55}？',question)
                    or re.search('建议|治疗|诊断|确诊|用药|停药|服用|剂量|药物|百分|阈值|恶化|治愈|无需|应该|必须|一定|手术|下降|升高|证明|排除|风险高|风险低',question)):
                raise ValueError
            generated[key]=question
            notes[key]=line
            if (not isinstance(line,str) or not re.fullmatch(r'[一-鿿，、]{9,75}。',line)
                    or TOPICS[key][0] not in line
                    or re.search('建议|治疗|诊断|确诊|用药|停药|服用|剂量|药物|百分|阈值|偏高|偏低|高于|低于|风险高|风险低|正常|异常|重度|轻度|中度|下降|升高|恶化|治愈|无需|应该|必须|一定|患者|你的|您的|证明|排除',line)):
                raise ValueError
        return dict(mode='local',notes=notes,questions=generated,device=device,seconds=seconds)
    except (OSError,subprocess.SubprocessError,ValueError,TypeError,KeyError):
        return dict(mode='template',notes=base,questions=questions,reason='加载、推理或解读校验失败')
    finally:
        LOCK.release()


def worker(payload,gpu):
    large=isinstance(payload,dict)
    if gpu:
        sys.path.insert(0,str(CUDA_DIR))
    import llama_cpp as llama
    if gpu and not llama.llama_supports_gpu_offload():
        raise RuntimeError
    model=llama.Llama(model_path=str(weights(large)),n_ctx=4096 if large else 1536,n_threads=min(6,os.cpu_count() or 2),
                      n_gpu_layers=-1 if gpu else 0,chat_format='chatml',verbose=gpu)
    expected='qwen314b' if large else 'qwen34binstruct2507'
    name=re.sub('[^a-z0-9]','',model.metadata.get('general.name','').lower())
    if model.metadata.get('general.architecture')!='qwen3' or name!=expected:
        raise ValueError
    if large:
        facts={k:[TOPICS[k][0],TOPICS[k][1],explanation(k,v)] for k,v in payload.items()}
        prompt=('为患者逐项解释检查目的。输入为关键词、用途和固定结论。先解释用途，再根据固定结论的局限拟写一个就诊问题。不要复述分级。'
                '每项用一句通俗中文包含原关键词，以句号结尾，紧接一句患者问医生的问题，以问号结尾。不写数字、字母、诊断、因果、风险等级或建议。'
                '只返回同键的JSON对象，值为字符串。'+json.dumps(facts,ensure_ascii=False)+'/no_think')
        answer=model.create_completion(prompt='<|im_start|>user\n'+prompt+'<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n',
            grammar=llama.LlamaGrammar.from_string('root ::= "{" pair ("," pair)* "}"\npair ::= "\\"" [a-z]+ "\\"" ":" "\\"" [一-鿿，、]+ "。" [一-鿿，、]+ "？" "\\""',verbose=False),
            temperature=0,max_tokens=600,stop=['<|im_end|>'])
        print(json.dumps(dict(text=answer['choices'][0]['text'])))
        return
    topic,branch=payload
    keyword,source,*_=TOPICS[topic]
    if branch is not None:
        source=model_source(topic,branch)
    prompt=(f'资料：{source}\n请从患者视角写两个准备向医生提出的简短问题。'
            f'第一句用“{keyword}”这个词，询问如何理解资料中的含义。第二句问解读时还有什么局限或需核对的资料。'
            '只提问，不回答，不推断病情，不涉及治疗建议。只写两行，每行一个自然的中文问句，以中文问号结尾。'
            '不要标题、序号、数字、引号、字母、空行或解释。')
    if branch is not None:
        focus='询问怎样进一步核实'
        if topic=='renal':
            focus='询问该与哪些既往肾脏检查对照'
        prompt=(f'资料：{source}\n患者已问过如何理解分级，请补充一个向医生提出的具体问题，'
                f'围绕资料最后一句，{focus}，必须使用“{keyword}”这个词。'
                '不要复述分级或数字，不推测病情，不提出治疗方法。'
                '只输出一句简短中文问句，仅用汉字和中文逗号，结尾用中文问号。')
    response=model.create_chat_completion(messages=[dict(role='user',content=prompt)],temperature=0,max_tokens=128)
    choice=response['choices'][0]
    if choice['finish_reason']!='stop':
        raise ValueError
    print(json.dumps(dict(text=choice['message']['content'])))


if __name__=='__main__' and len(sys.argv)==3 and sys.argv[1]=='--worker':
    worker(json.load(sys.stdin),sys.argv[2]=='gpu')
