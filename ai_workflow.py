import json
import os
import re
from typing import Any, TypedDict

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field


MODEL_NAME = os.getenv("JOB_AGENT_MODEL", "qwen3:4b")


class ResumeProfile(BaseModel):
    summary: str = Field(description="Short evidence-based candidate summary")
    skills: list[str] = Field(description="Technical and role-relevant skills stated in the resume")
    experience_level: str = Field(description="Likely level, such as student, intern, junior, or experienced")


class JobFit(BaseModel):
    job_id: str
    relevant: bool
    score: int = Field(ge=0, le=100)
    matched_skills: list[str]
    skill_gaps: list[str]
    explanation: str


class JobFitBatch(BaseModel):
    matches: list[JobFit]


class WorkflowState(TypedDict, total=False):
    resume_text: str
    user_skills: list[str]
    role: str
    jobs: list[dict[str, Any]]
    profile: dict[str, Any]
    ranked_jobs: list[dict[str, Any]]


def _model():
    return ChatOllama(model=MODEL_NAME, temperature=0, format="json")


def _remove_html(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", value or "")).strip()


def _extract_profile(state: WorkflowState) -> dict[str, Any]:
    parser = PydanticOutputParser(pydantic_object=ResumeProfile)
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "Extract a concise job-search profile from the resume. "
                "Use only information supported by the resume. Do not infer "
                "personal traits or invent qualifications. Include skills the "
                "user supplied if they are supported by the resume.\n{format_instructions}",
            ),
            (
                "human",
                "Target role: {role}\nUser-reviewed skills: {user_skills}\nResume text:\n{resume_text}",
            ),
        ]
    )
    chain = prompt | _model() | parser
    profile = chain.invoke(
        {
            "role": state["role"],
            "user_skills": ", ".join(state.get("user_skills", [])),
            "resume_text": state["resume_text"][:18000],
            "format_instructions": parser.get_format_instructions(),
        }
    )
    profile_data = profile.model_dump()
    profile_data["skills"] = list(dict.fromkeys(
        [*state.get("user_skills", []), *profile_data["skills"]]
    ))
    return {"profile": profile_data}


def _match_jobs(state: WorkflowState) -> dict[str, Any]:
    parser = PydanticOutputParser(pydantic_object=JobFitBatch)
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "Evaluate each job against the candidate profile and target role. "
                "Return one result for every supplied job, preserving its job_id. "
                "Score fit from 0 to 100 based on relevant required skills, role "
                "alignment, and experience level. Do not reward generic words such "
                "as AI or Git by themselves. Treat missing job details as unknown, "
                "not as evidence the candidate lacks a skill. Do not claim a skill "
                "is present unless the resume supports it. Keep explanations short.\n"
                "{format_instructions}",
            ),
            (
                "human",
                "Target role: {role}\nCandidate profile:\n{profile}\nJobs (JSON):\n{jobs}",
            ),
        ]
    )

    jobs_for_prompt = []
    originals = {}
    for index, job in enumerate(state["jobs"]):
        job_id = str(job.get("guid") or job.get("applicationLink") or index)
        originals[job_id] = job
        jobs_for_prompt.append(
            {
                "job_id": job_id,
                "title": job.get("title", ""),
                "company": job.get("companyName", ""),
                "location": job.get("location", ""),
                "work_mode": job.get("workMode", ""),
                "source": job.get("sourceName", ""),
                "location_restrictions": job.get("locationRestrictions", []),
                "excerpt": job.get("excerpt", ""),
                "description": _remove_html(job.get("description", ""))[:1800],
            }
        )

    chain = prompt | _model() | parser
    assessment = chain.invoke(
        {
            "role": state["role"],
            "profile": json.dumps(state["profile"], ensure_ascii=False),
            "jobs": json.dumps(jobs_for_prompt, ensure_ascii=False),
            "format_instructions": parser.get_format_instructions(),
        }
    )

    ranked = []
    for result in assessment.matches:
        if not result.relevant:
            continue
        job = originals.get(result.job_id)
        if not job:
            continue
        ranked.append(
            {
                "job": job,
                "score": result.score,
                "relevant": result.relevant,
                "matched_skills": result.matched_skills,
                "skill_gaps": result.skill_gaps,
                "explanation": result.explanation,
            }
        )

    ranked.sort(key=lambda item: item["score"], reverse=True)
    return {"ranked_jobs": ranked}


_builder = StateGraph(WorkflowState)
_builder.add_node("extract_resume_profile", _extract_profile)
_builder.add_node("assess_job_fit", _match_jobs)
_builder.add_edge(START, "extract_resume_profile")
_builder.add_edge("extract_resume_profile", "assess_job_fit")
_builder.add_edge("assess_job_fit", END)
_job_search_graph = _builder.compile()


def run_job_matching(
    resume_text: str,
    user_skills: list[str],
    role: str,
    jobs: list[dict[str, Any]],
) -> dict[str, Any]:
    """Run resume profiling and job-fit assessment through LangGraph."""
    return _job_search_graph.invoke(
        {
            "resume_text": resume_text,
            "user_skills": user_skills,
            "role": role,
            "jobs": jobs,
        }
    )
