from pathlib import Path
import zipfile
root=Path(__file__).resolve().parent
with zipfile.ZipFile(root/'Bhoj-AWS.zip','w',zipfile.ZIP_DEFLATED) as z:
    for name in ['server.py','planner.py','inference.py','forest.json','model.py','public/index.html','public/app.js','public/style.css','public/passes.js']:
        z.write(root/name,'bundle/'+name)
    for name in ['template.yaml','deploy.sh','README.md']:
        z.writestr(name,(root/name).read_text(encoding='utf-8-sig').encode())
with zipfile.ZipFile(root/'Bhoj-AWS.zip') as z:
    assert z.testzip() is None
    print(z.namelist())
