"""Package the reviewed Windows build and test the extracted artifact before publication."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import tempfile,subprocess,sys,hashlib

base=Path(__file__).resolve().parents[1]
root=base/'release/1.0.0'
folder=root/'MedEvidence'
dest=root.parent/'MedEvidence-1.0.0-win64.zip'
sidecar=dest.with_suffix('.zip.sha256')
verify='--verify-only' in sys.argv
if not __debug__:raise RuntimeError('Run acceptance without -O')
if not verify and (dest.exists() or sidecar.exists()):raise FileExistsError(dest)

def digest(file):
    with file.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()

files={'Install.cmd':base/'Install.cmd','README.txt':base/'docs/offline.md','CHANGELOG.txt':base/'docs/release-1.0.md'}
sources={k:base/k for k in """
docs/fields.csv docs/routine.csv docs/domain-results.json docs/stability-results.json
models/development_limits.json models/strata.json models/strata.ubj research/regions.json
ui/batch_plan.js ui/catalog.js ui/domain.js ui/entry.js ui/index.html ui/local_language.js ui/main.js
ui/patient_draft.js ui/research.js ui/scan_csv.js ui/scan_review.js ui/scan.js ui/shell.js ui/studies.js ui/style.css ui/workspace.js
""".split()}
sources['Web/124353.pdf']=base.parent/'Web/124353.pdf'
for name in 'inference_pipeline.joblib reproduced_best_model.joblib selected_features.json'.split():
    sources[name]=base.parent/'paper_run'/name
runtime=set("""cv2 markupsafe numpy numpy.libs onnxruntime pandas pandas.libs PIL pyclipper pypdfium2
pypdfium2_raw pytz rapidocr_onnxruntime scipy scipy.libs setuptools shapely Shapely.libs sklearn tzdata xgboost yaml
click-8.5.1.dist-info flask-3.0.3.dist-info itsdangerous-2.2.0.dist-info markupsafe-3.0.4.dist-info
pypdfium2-5.16.0.dist-info rapidocr_onnxruntime-1.4.4.dist-info werkzeug-3.1.9.dist-info""".split())
ocr={'rapidocr_onnxruntime/models/'+n+'.onnx' for n in
     ('ch_PP-OCRv4_det_infer','ch_PP-OCRv4_rec_infer','ch_ppocr_mobile_v2.0_cls_infer')}
internal=folder/'_internal'
files['MedEvidence/MedEvidence.exe']=folder/'MedEvidence.exe'
for key,src in sources.items():
    assert digest(internal/key)==digest(src),key
for key in ocr:assert (internal/key).is_file()
for file in sorted(internal.rglob('*')):
    if not file.is_file():continue
    key=file.relative_to(internal).as_posix()
    if key.startswith('sklearn/datasets/'):continue
    if key not in sources and key not in ocr and key!='base_library.zip':
        if '/' in key:
            assert key.split('/')[0] in runtime,key
            assert file.suffix.lower() in (' .build .c .cpp .css .dll .gz .h .ijg .json .lib .md .pxd .pxi .py .pyd .pyx .rst .tab .tp .tpl .txt .typed .yaml .zi'.split()+['']),key
            assert not set(file.parts)&{'__pycache__','.cache','.git'},key
        else:assert file.suffix.lower() in ('.pyd','.dll'),key
    files[file.relative_to(root).as_posix()]=file

with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
    archive=dest if verify else Path(tmp)/dest.name
    if verify:assert sidecar.read_text('ascii').split()==[digest(dest),dest.name]
    else:
        with ZipFile(archive,'x',compression=ZIP_DEFLATED,compresslevel=3) as z:
            for name,file in files.items():z.write(file,name)
    with ZipFile(archive) as z:
        assert z.namelist()==list(files)
        z.extractall(tmp)
    for name,file in files.items():assert digest(Path(tmp)/name)==digest(file),name
    subprocess.run([sys.executable,'-B',str(base/'research/check_release.py'),str(Path(tmp)/'MedEvidence/MedEvidence.exe')],check=True)
    if not verify:
        archive.rename(dest)
        with sidecar.open('x',encoding='ascii') as out:out.write(digest(dest)+'  '+dest.name+'\n')
print('Verified ZIP',dest,dest.stat().st_size,len(files),digest(dest))
