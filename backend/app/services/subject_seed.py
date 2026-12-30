from sqlalchemy.orm import Session
from app.models.models import Subject, Topic

DEFAULT_SUBJECTS_CATALOG = [
    {
        "title": "Data Structures & Algorithms",
        "code": "CS201",
        "color": "#4F46E5",
        "description": "Arrays, Trees, Graphs, Sorting, Hash Maps & Dynamic Programming",
        "topics": [
            {"title": "Binary Search Trees & Balancing", "order": 1, "mastery_level": 80.0, "is_weak": False},
            {"title": "Graph Traversal (BFS & DFS)", "order": 2, "mastery_level": 65.0, "is_weak": False},
            {"title": "Dynamic Programming Basics", "order": 3, "mastery_level": 40.0, "is_weak": True}
        ]
    },
    {
        "title": "Database Management Systems",
        "code": "CS304",
        "color": "#0EA5E9",
        "description": "Relational algebra, SQL optimization, Indexing & Transactions",
        "topics": [
            {"title": "Relational Algebra & SQL Joins", "order": 1, "mastery_level": 85.0, "is_weak": False},
            {"title": "B-Trees & Hash Indexing", "order": 2, "mastery_level": 45.0, "is_weak": True}
        ]
    },
    {
        "title": "Artificial Intelligence & ML",
        "code": "CS401",
        "color": "#8B5CF6",
        "description": "Supervised Learning, Neural Networks, Deep Learning & LLMs",
        "topics": [
            {"title": "Linear Regression & Gradient Descent", "order": 1, "mastery_level": 75.0, "is_weak": False},
            {"title": "Neural Networks & Backpropagation", "order": 2, "mastery_level": 50.0, "is_weak": False},
            {"title": "Transformer Architecture & Attention", "order": 3, "mastery_level": 35.0, "is_weak": True}
        ]
    },
    {
        "title": "Operating Systems",
        "code": "CS301",
        "color": "#F59E0B",
        "description": "Process scheduling, Memory paging, Concurrency & File systems",
        "topics": [
            {"title": "Process Scheduling & Deadlocks", "order": 1, "mastery_level": 70.0, "is_weak": False},
            {"title": "Virtual Memory & Page Replacement", "order": 2, "mastery_level": 55.0, "is_weak": False}
        ]
    },
    {
        "title": "Computer Networks",
        "code": "CS302",
        "color": "#10B981",
        "description": "TCP/IP stack, Routing protocols, HTTP/3 & Network security",
        "topics": [
            {"title": "TCP 3-Way Handshake & Congestion Control", "order": 1, "mastery_level": 60.0, "is_weak": False},
            {"title": "DNS, TLS/SSL & HTTP Protocols", "order": 2, "mastery_level": 80.0, "is_weak": False}
        ]
    },
    {
        "title": "Linear Algebra & Calculus",
        "code": "MATH201",
        "color": "#EC4899",
        "description": "Matrix transformations, Eigenvalues, Vector spaces & Derivatives",
        "topics": [
            {"title": "Matrix Multiplication & Inverses", "order": 1, "mastery_level": 90.0, "is_weak": False},
            {"title": "Eigenvalues & Eigenvectors", "order": 2, "mastery_level": 40.0, "is_weak": True},
            {"title": "Partial Derivatives & Gradients", "order": 3, "mastery_level": 65.0, "is_weak": False}
        ]
    },
    {
        "title": "Discrete Mathematics",
        "code": "MATH102",
        "color": "#6366F1",
        "description": "Logic proofs, Set theory, Combinatorics & Graph theory",
        "topics": [
            {"title": "Propositional & Predicate Logic", "order": 1, "mastery_level": 75.0, "is_weak": False},
            {"title": "Combinatorics & Permutations", "order": 2, "mastery_level": 50.0, "is_weak": False}
        ]
    },
    {
        "title": "Classical & Quantum Physics",
        "code": "PHYS101",
        "color": "#EF4444",
        "description": "Mechanics, Electromagnetism, Thermodynamics & Wave Optics",
        "topics": [
            {"title": "Newton's Laws of Motion & Momentum", "order": 1, "mastery_level": 85.0, "is_weak": False},
            {"title": "Thermodynamics & Entropy", "order": 2, "mastery_level": 60.0, "is_weak": False},
            {"title": "Quantum Mechanics & Wave Functions", "order": 3, "mastery_level": 30.0, "is_weak": True}
        ]
    },
    {
        "title": "General & Organic Chemistry",
        "code": "CHEM101",
        "color": "#14B8A6",
        "description": "Atomic structure, Chemical bonding, Reaction mechanisms & Stoichiometry",
        "topics": [
            {"title": "Chemical Bonding & Molecular Orbitals", "order": 1, "mastery_level": 70.0, "is_weak": False},
            {"title": "Organic Reaction Mechanisms (SN1/SN2)", "order": 2, "mastery_level": 45.0, "is_weak": True}
        ]
    },
    {
        "title": "Cell Biology & Genetics",
        "code": "BIO101",
        "color": "#22C55E",
        "description": "Cellular respiration, DNA replication, Gene expression & Evolution",
        "topics": [
            {"title": "Cellular Respiration & ATP Production", "order": 1, "mastery_level": 80.0, "is_weak": False},
            {"title": "DNA Replication & Transcription", "order": 2, "mastery_level": 65.0, "is_weak": False}
        ]
    },
    {
        "title": "Micro & Macroeconomics",
        "code": "ECON101",
        "color": "#F97316",
        "description": "Supply & Demand, Elasticity, GDP, Inflation & Monetary Policy",
        "topics": [
            {"title": "Supply, Demand & Market Equilibrium", "order": 1, "mastery_level": 90.0, "is_weak": False},
            {"title": "Fiscal & Monetary Policy Mechanics", "order": 2, "mastery_level": 55.0, "is_weak": False}
        ]
    },
    {
        "title": "World History & Civilizations",
        "code": "HIST101",
        "color": "#A855F7",
        "description": "Ancient Empires, Industrial Revolution, World Wars & Modern History",
        "topics": [
            {"title": "Ancient Civilizations & Trade Routes", "order": 1, "mastery_level": 75.0, "is_weak": False},
            {"title": "Industrial Revolution & Globalization", "order": 2, "mastery_level": 70.0, "is_weak": False}
        ]
    },
    {
        "title": "General Psychology",
        "code": "PSY101",
        "color": "#06B6D4",
        "description": "Cognitive processes, Behaviorism, Memory systems & Neurobiology",
        "topics": [
            {"title": "Memory Models (Short-term vs Long-term)", "order": 1, "mastery_level": 85.0, "is_weak": False},
            {"title": "Classical & Operant Conditioning", "order": 2, "mastery_level": 80.0, "is_weak": False}
        ]
    },
    {
        "title": "Financial Accounting & Finance",
        "code": "FIN201",
        "color": "#3B82F6",
        "description": "Balance sheets, Cash flow statements, Valuation & Capital budgeting",
        "topics": [
            {"title": "Financial Statements Analysis", "order": 1, "mastery_level": 70.0, "is_weak": False},
            {"title": "Net Present Value & Discounted Cash Flow", "order": 2, "mastery_level": 40.0, "is_weak": True}
        ]
    }
]

def seed_default_subjects_for_user(db: Session, user_id: int) -> int:
    """Seeds default subjects for a user if missing. Returns number of subjects added."""
    existing_titles = {
        s.title.strip().lower() 
        for s in db.query(Subject).filter(Subject.user_id == user_id).all()
    }

    added_count = 0
    for catalog_item in DEFAULT_SUBJECTS_CATALOG:
        t_lower = catalog_item["title"].strip().lower()
        if t_lower not in existing_titles:
            sub = Subject(
                user_id=user_id,
                title=catalog_item["title"],
                code=catalog_item["code"],
                color=catalog_item["color"],
                description=catalog_item["description"]
            )
            db.add(sub)
            db.commit()
            db.refresh(sub)
            added_count += 1

            for top in catalog_item.get("topics", []):
                topic_obj = Topic(
                    subject_id=sub.id,
                    title=top["title"],
                    order=top["order"],
                    mastery_level=top.get("mastery_level", 50.0),
                    is_weak=top.get("is_weak", False)
                )
                db.add(topic_obj)
            db.commit()

    return added_count
