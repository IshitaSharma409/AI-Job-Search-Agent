"""Canonical skill normalization and extraction service."""

import re
import html
from typing import List, Dict

SKILL_ALIASES: Dict[str, List[str]] = {
    "Python": ["python", "python3", "py"],
    "SQL": ["sql", "mysql", "postgresql", "postgres", "sqlite"],
    "Data analysis": ["data analysis", "data analytics", "data analyst", "analytics"],
    "Machine learning": ["machine learning", "supervised learning", "unsupervised learning", " ml ", "ml engineer"],
    "Deep learning": ["deep learning", "neural network", "neural networks", "cnn", "rnn"],
    "Artificial intelligence": ["artificial intelligence", "ai/ml", " ai "],
    "Generative AI": ["generative ai", "gen ai", "llm", "large language model", "rag"],
    "Natural language processing": ["natural language processing", "nlp"],
    "Computer vision": ["computer vision", "opencv"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch", "torch"],
    "Scikit-learn": ["scikit-learn", "scikit learn", "sklearn"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "FastAPI": ["fastapi", "fast api"],
    "Flask": ["flask"],
    "Django": ["django"],
    "React": ["react", "react.js", "reactjs"],
    "Node.js": ["node.js", "nodejs"],
    "JavaScript": ["javascript", "js", "typescript", "ts"],
    "Docker": ["docker", "containerization"],
    "Kubernetes": ["kubernetes", "k8s"],
    "AWS": ["aws", "amazon web services"],
    "Azure": ["azure", "microsoft azure"],
    "Google Cloud": ["google cloud", "gcp"],
    "Git": ["git", "github", "gitlab"],
    "Linux": ["linux", "ubuntu"],
    "LangChain": ["langchain"],
    "LangGraph": ["langgraph"],
    "ChromaDB": ["chromadb", "chroma db"],
    "Sentence Transformers": ["sentence-transformers", "sentence transformers"],
    "Excel": ["excel", "ms excel", "microsoft excel"],
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Matplotlib": ["matplotlib"],
    "Seaborn": ["seaborn"],
    "Statistics": ["statistics", "statistical analysis", "statistical"],
    "Data Cleaning": ["data cleaning", "data preprocessing"],
    "Exploratory Data Analysis": ["exploratory data analysis", "eda"],
}

SKILL_SEARCH_GROUPS = [
    ("Machine Learning Engineer", ["Machine learning", "Deep learning", "Artificial intelligence", "Python"]),
    ("Data Analyst", ["Data analysis", "SQL", "Python", "Pandas"]),
    ("Python Backend Developer", ["Python", "FastAPI", "SQL", "Docker", "Git"]),
    ("AI Engineer", ["Generative AI", "LangGraph", "LangChain", "Python", "PyTorch"]),
    ("Full Stack Developer", ["React", "JavaScript", "Python", "FastAPI", "SQL"]),
]


def clean_text(raw: str) -> str:
    """Normalize whitespace and strip HTML markup."""
    text = html.unescape(re.sub(r"<[^>]*>", " ", str(raw or "")))
    return re.sub(r"\s+", " ", text).strip()


def extract_skills_from_text(text: str) -> List[str]:
    """Extract canonical skills from resume or job description text."""
    normalized = text.replace("\u00ad", "")
    normalized = re.sub(r"[\u2010\u2011\u2012\u2013\u2014]", "-", normalized)
    normalized = re.sub(r"-\s*\n\s*", "-", normalized)
    normalized = re.sub(r"\s+", " ", normalized).lower()
    normalized = f" {normalized} "

    found: List[str] = []
    for skill_name, aliases in SKILL_ALIASES.items():
        if any(alias in normalized for alias in aliases):
            found.append(skill_name)
    return found


def generate_search_queries_from_skills(skills: List[str]) -> List[str]:
    """Derive focused job search queries from candidate skills."""
    skill_set = {s.lower() for s in skills}
    queries = []
    for query, group in SKILL_SEARCH_GROUPS:
        if any(g.lower() in skill_set for g in group):
            queries.append(query)
    if not queries and skills:
        queries = [" ".join(skills[:3])]
    return list(dict.fromkeys(queries))[:4]
