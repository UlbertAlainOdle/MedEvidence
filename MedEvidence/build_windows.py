"""Windows onedir build. Allowlist runtime data only. Requires PyInstaller."""
import os,sys,tempfile,subprocess
from pathlib import Path
base=Path(__file__).resolve().parent
paper=base.parent/'paper_run'
work=Path(tempfile.mkdtemp(prefix='med-pack-'))
print(work,flush=True)
args=['--onedir','--name','MedEvidence','--distpath',str(base/'release'/'1.0.0'),'--workpath',str(work),'--specpath',str(work),'--paths',str(paper),'--log-level','WARN']
args.extend(['--hidden-import','sklearn.impute._base','--hidden-import','sklearn.preprocessing._data','--hidden-import','sklearn.feature_selection._variance_threshold','--hidden-import','sklearn.preprocessing._polynomial','--hidden-import','pandas._libs.tslibs.base'])
for mod in 'llama_cpp matplotlib IPython jupyterlab notebook torch torchvision tensorflow transformers keras pytest PyQt5 PyQt6 PySide6 dask distributed numba statsmodels skimage sympy sphinx tkinter seaborn imblearn boto3 plotly pyarrow tables h5py lxml sqlalchemy zarr cupy'.split():
    args.extend(['--exclude-module',mod])
for mod in ['rapidocr_onnxruntime','pypdfium2_raw']:
    args.extend(['--collect-all',mod])
args.extend(['--collect-data','xgboost','--collect-binaries','xgboost','--collect-binaries','onnxruntime'])
for name in 'batch_plan.js catalog.js domain.js entry.js index.html local_language.js main.js patient_draft.js research.js scan_csv.js scan_review.js scan.js shell.js studies.js style.css workspace.js'.split():
    args.extend(['--add-data',str(base/'ui'/name)+os.pathsep+'ui'])
for name in ['docs/fields.csv','docs/routine.csv','docs/domain-results.json','docs/stability-results.json','models/development_limits.json','models/strata.json','models/strata.ubj','research/regions.json','../Web/124353.pdf']:
    dest=Path(name).parent.name
    args.extend(['--add-data',str((base/name).resolve())+os.pathsep+dest])
for name in ['inference_pipeline.joblib','reproduced_best_model.joblib','selected_features.json']:
    args.extend(['--add-data',str(paper/name)+os.pathsep+'.'])
subprocess.run([sys.executable,'-m','PyInstaller',*args,str(base/'app.py')],cwd=base,check=True)
