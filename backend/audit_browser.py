"""Serve the built SPA on the disposable audit API without a development proxy."""
import os
if os.getenv('SPARELINK_MODE')!='audit' or os.getenv('MYSQL_PORT')!='13386':
    raise RuntimeError('Disposable stack only')
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.main import app
from pathlib import Path

dist=Path(__file__).resolve().parents[1]/'frontend'/'dist'
app.mount('/assets',StaticFiles(directory=dist/'assets'))

@app.get('/{path:path}')
def index(path:str):
    return FileResponse(dist/'index.html')
