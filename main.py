import os
from pathlib import Path
from fastapi import Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from graph import run_research

app = FastAPI(title="SalesIntelligenceAI")
BASE = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=BASE / 'static'), name='static')
templates = Jinja2Templates(directory=BASE / 'templates')

