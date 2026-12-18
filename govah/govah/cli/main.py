from __future__ import annotations

import json
from typing import Optional

import typer

app = typer.Typer(add_completion=False, help="Govah CLI — Step1 evidence · Step2 roles · build")


@app.command("train")
def train():
    """Train local IE models (TF-IDF+LinearSVC reviews, CRF skills) → artifacts/models/."""
    from govah.ml.train_all import main as train_main

    train_main()


@app.command("build")
def build(
    llm: bool = typer.Option(False, help="Use LLM if GOVAH_LLM_API_KEY / OPENAI_API_KEY set"),
    job_limit: Optional[int] = typer.Option(None, help="Optional cap on jobs processed"),
    no_ml: bool = typer.Option(False, help="Force heuristic IE even if models exist"),
):
    """Run offline IE pipeline → artifacts/precomputed/ (ML models by default)."""
    from govah.ie.pipeline import run_offline_pipeline

    summary = run_offline_pipeline(use_llm=llm, job_limit=job_limit, prefer_ml=not no_ml)
    typer.echo(json.dumps(summary, ensure_ascii=False, indent=2))


@app.command("step1")
def step1(professor: str = typer.Argument(..., help="Professor name query")):
    """Step1: evidence card for a professor (claims, hints, conflicts)."""
    from govah.online.query import GovahIndex

    res = GovahIndex().step1_professor_evidence(professor)
    typer.echo(json.dumps(res, ensure_ascii=False, indent=2))


@app.command("step2")
def step2(role: str = typer.Argument(..., help="Job role, e.g. backend / بک‌اند")):
    """Step2: weighted skills for a role + related course signals."""
    from govah.online.query import GovahIndex

    res = GovahIndex().step2_role_skills(role)
    typer.echo(json.dumps(res, ensure_ascii=False, indent=2))


@app.command("rank")
def rank(role: str = typer.Argument(..., help="Target role for elective ranking")):
    from govah.online.query import GovahIndex

    res = GovahIndex().elective_rank_stub(role)
    typer.echo(json.dumps(res, ensure_ascii=False, indent=2))


@app.command("conflicts")
def conflicts(professor: Optional[str] = typer.Argument(None, help="Optional professor filter")):
    """Show claim support/contradict pairs."""
    from govah.online.query import GovahIndex

    res = GovahIndex().list_conflicts(professor)
    typer.echo(json.dumps(res, ensure_ascii=False, indent=2))


@app.command("coverage")
def coverage():
    """Faculty roster coverage gaps (reviews / thin / missing)."""
    from govah.online.query import GovahIndex

    res = GovahIndex().coverage_report()
    typer.echo(json.dumps(res, ensure_ascii=False, indent=2))


@app.command("serve")
def serve(host: str = "127.0.0.1", port: int = 8000):
    """Start FastAPI (uvicorn)."""
    import uvicorn

    uvicorn.run("govah.api.app:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    app()
