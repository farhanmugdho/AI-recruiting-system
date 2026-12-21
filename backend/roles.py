"""CSE job roles offered in the application form.

Each role carries a short description and a recommended skill set. The UI uses
this catalog to populate the job selector; the screening engine uses the
selected skills as the requirements to match against the CV/GitHub evidence.
"""

from typing import Dict, List, Any

ROLE_GROUPS: List[Dict[str, Any]] = [
    {
        "group": "1. Software Development & Engineering",
        "roles": [
            {
                "title": "Frontend Engineer",
                "description": "Builds user interfaces and browser experiences (React/Next.js, TypeScript, accessibility, performance).",
                "skills": ["React", "Next.js", "TypeScript", "JavaScript", "HTML", "CSS", "Tailwind", "Accessibility", "Web Performance", "Git"],
            },
            {
                "title": "Backend Engineer",
                "description": "Designs APIs, databases, auth, queues, and business logic (Java/Spring, Go, Node.js, Python, .NET, SQL/NoSQL).",
                "skills": ["Python", "Java", "Spring Boot", "Go", "Node.js", ".NET", "SQL", "PostgreSQL", "MongoDB", "REST", "Redis", "Docker"],
            },
            {
                "title": "Full-Stack Engineer",
                "description": "Owns features end-to-end across UI, APIs, and deployment.",
                "skills": ["React", "TypeScript", "Python", "FastAPI", "Node.js", "SQL", "Docker", "Git", "REST", "AWS"],
            },
            {
                "title": "Mobile App Engineer",
                "description": "Builds iOS/Android or cross-platform apps (Swift, Kotlin, Flutter, React Native).",
                "skills": ["Swift", "Kotlin", "Flutter", "React Native", "Android", "iOS", "REST", "Git", "UI Testing"],
            },
            {
                "title": "Desktop / Systems / Graphics Engineer",
                "description": "Works closer to the OS, compilers, game engines, or rendering pipelines (C/C++, Rust, Vulkan/WebGPU).",
                "skills": ["C++", "C", "Rust", "Linux", "OpenGL", "Vulkan", "WebGPU", "Data Structures", "Algorithms", "Git"],
            },
            {
                "title": "Junior Software Engineer",
                "description": "Entry-level engineering role focused on fundamentals, shipped projects, and growth.",
                "skills": ["Python", "Java", "Data Structures", "Algorithms", "SQL", "REST", "OOP", "Git"],
            },
        ],
    },
    {
        "group": "2. Cloud, DevOps & Infrastructure",
        "roles": [
            {
                "title": "DevOps Engineer",
                "description": "Automates CI/CD pipelines, infrastructure as code (Terraform), and release workflows.",
                "skills": ["Docker", "Kubernetes", "Terraform", "CI/CD", "GitHub Actions", "Jenkins", "AWS", "Linux", "Bash", "Git"],
            },
            {
                "title": "Site Reliability Engineer (SRE)",
                "description": "Focuses on uptime, SLAs, observability, incident response, and capacity planning.",
                "skills": ["Kubernetes", "Prometheus", "Grafana", "Observability", "Incident Response", "SLA", "Linux", "Python", "AWS", "Terraform"],
            },
            {
                "title": "Cloud / Platform Engineer",
                "description": "Builds internal developer platforms, Kubernetes clusters, and multi-region networking.",
                "skills": ["Kubernetes", "AWS", "Azure", "GCP", "Terraform", "Docker", "Networking", "Python", "Go", "Helm"],
            },
            {
                "title": "Database Administrator (DBA) / Storage Engineer",
                "description": "Tunes query plans, sharding, backups, and high-availability clusters.",
                "skills": ["SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis", "Sharding", "Backups", "High Availability", "Linux", "Performance Tuning"],
            },
        ],
    },
    {
        "group": "3. Data, Analytics & AI/ML",
        "roles": [
            {
                "title": "Data Analyst / BI Engineer",
                "description": "Turns raw tables into dashboards, KPIs, and SQL/Python reports.",
                "skills": ["SQL", "Python", "Pandas", "NumPy", "Tableau", "Power BI", "Excel", "Data Visualization", "Statistics", "Git"],
            },
            {
                "title": "Data Engineer",
                "description": "Builds ETL/ELT pipelines, warehouses, and streaming ingestion (Spark, Airflow, Kafka).",
                "skills": ["Python", "SQL", "ETL", "Apache Spark", "Airflow", "Kafka", "Data Warehouse", "AWS", "Docker", "Git"],
            },
            {
                "title": "Machine Learning (ML) Engineer",
                "description": "Trains, evaluates, and ships models into production (PyTorch, feature stores, inference APIs).",
                "skills": ["Python", "PyTorch", "TensorFlow", "scikit-learn", "Machine Learning", "Feature Store", "Model Deployment", "FastAPI", "SQL", "Docker"],
            },
            {
                "title": "AI / Applied LLM Engineer",
                "description": "Builds RAG systems, agents, evaluation harnesses, and guardrails around foundation models.",
                "skills": ["Python", "LLM", "RAG", "LangChain", "Prompt Engineering", "NLP", "PyTorch", "FastAPI", "Evaluation", "Docker"],
            },
            {
                "title": "Research Scientist / AI Researcher",
                "description": "Focuses on novel architectures, optimization, math-heavy modeling, and publications.",
                "skills": ["Python", "PyTorch", "Deep Learning", "Mathematics", "Research", "Statistics", "NLP", "CUDA", "Git", "Writing"],
            },
        ],
    },
    {
        "group": "4. Cybersecurity",
        "roles": [
            {
                "title": "Security Analyst / SOC Engineer",
                "description": "Monitors alerts, investigates intrusions, and handles incident response.",
                "skills": ["SIEM", "Threat Analysis", "Incident Response", "Network Security", "Linux", "Python", "Log Analysis", "Cybersecurity", "Git", "Documentation"],
            },
            {
                "title": "Penetration Tester / Offensive Security Engineer",
                "description": "Simulates attacks on web apps, networks, and APIs (CTF/PortSwagger practice helps).",
                "skills": ["Penetration Testing", "Web Security", "Network Security", "Burp Suite", "Python", "Linux", "CTF", "OWASP", "Reporting", "Git"],
            },
            {
                "title": "Application Security (AppSec) / Product Security Engineer",
                "description": "Runs threat modeling, code reviews, SAST/DAST, and secure SDLC checks.",
                "skills": ["AppSec", "Threat Modeling", "SAST", "DAST", "Code Review", "OWASP", "Secure SDLC", "Python", "Git", "Documentation"],
            },
            {
                "title": "Cloud Security / IAM Engineer",
                "description": "Hardens cloud configs, secrets, network boundaries, and identity policies.",
                "skills": ["AWS", "Azure", "IAM", "Cloud Security", "Secrets Management", "Networking", "Terraform", "Python", "Kubernetes", "Linux"],
            },
            {
                "title": "Reverse Engineer / Malware Analyst",
                "description": "Analyzes binaries, firmware, and exploit mechanics.",
                "skills": ["Reverse Engineering", "Malware Analysis", "C", "C++", "Assembly", "Debugging", "Linux", "Python", "Binary Analysis", "Documentation"],
            },
            {
                "title": "Cybersecurity Engineer",
                "description": "General security engineering role covering monitoring, hardening, and response.",
                "skills": ["Network Security", "Threat Analysis", "SIEM", "Incident Response", "Linux", "Scripting", "Cybersecurity", "Git", "Documentation"],
            },
        ],
    },
    {
        "group": "5. Quality, Testing & Developer Experience",
        "roles": [
            {
                "title": "QA / SDET (Software Development Engineer in Test)",
                "description": "Writes automated unit, integration, load, and end-to-end test suites.",
                "skills": ["Testing", "Unit Testing", "Integration Testing", "Playwright", "Selenium", "Load Testing", "Python", "JavaScript", "CI/CD", "Git"],
            },
            {
                "title": "Developer Advocate / Solutions Architect",
                "description": "Bridges engineering and customers through demos, docs, SDKs, and PoCs.",
                "skills": ["Developer Experience", "SDK", "API Design", "Technical Writing", "Public Speaking", "Python", "JavaScript", "Cloud", "Git", "Documentation"],
            },
            {
                "title": "Technical Writer (Developer Docs)",
                "description": "Writes API references, architecture guides, and tutorials.",
                "skills": ["Technical Writing", "API Documentation", "Markdown", "Git", "REST", "Developer Experience", "Editing", "Research", "Diagrams", "English"],
            },
        ],
    },
    {
        "group": "6. Hardware, Embedded & Edge",
        "roles": [
            {
                "title": "Embedded Systems Engineer",
                "description": "Writes firmware for microcontrollers and RTOS (C/C++, Rust, SPI/I2C/UART).",
                "skills": ["C", "C++", "Rust", "RTOS", "Microcontrollers", "SPI", "I2C", "UART", "Debugging", "Git"],
            },
            {
                "title": "IoT Engineer",
                "description": "Connects sensors, edge gateways, MQTT telemetry, and cloud backends.",
                "skills": ["MQTT", "IoT", "Python", "C", "Sensors", "Edge Computing", "AWS", "Networking", "Docker", "Git"],
            },
            {
                "title": "VLSI / FPGA / Digital Design Engineer",
                "description": "Works on RTL design, verification, and hardware acceleration (needs EDA depth).",
                "skills": ["Verilog", "VHDL", "FPGA", "RTL", "Digital Design", "Verification", "VLSI", "C++", "Linux", "Git"],
            },
            {
                "title": "Robotics / Controls Engineer",
                "description": "Combines SLAM, perception, kinematics, and real-time control loops.",
                "skills": ["ROS", "Python", "C++", "SLAM", "Computer Vision", "Control Systems", "Kinematics", "Linux", "Sensors", "Git"],
            },
        ],
    },
    {
        "group": "7. Product, Management & Hybrid Business Roles",
        "roles": [
            {
                "title": "Product Manager (Technical PM)",
                "description": "Defines roadmaps, specs, trade-offs, and metrics with engineering and design.",
                "skills": ["Product Management", "Roadmapping", "Requirements", "Analytics", "SQL", "Agile", "Communication", "User Research", "Metrics", "Documentation"],
            },
            {
                "title": "Technical Program Manager (TPM)",
                "description": "Coordinates cross-team dependencies, timelines, and migrations.",
                "skills": ["Program Management", "Agile", "Risk Management", "Communication", "Roadmapping", "SQL", "Cloud", "Documentation", "Stakeholder Management", "Git"],
            },
            {
                "title": "Quantitative Developer / FinTech Engineer",
                "description": "Builds low-latency trading systems, risk engines, or payment rails.",
                "skills": ["Python", "C++", "Low Latency", "Mathematics", "Statistics", "SQL", "Risk Management", "FinTech", "Linux", "Git"],
            },
            {
                "title": "Tech Recruiter / Technical Sourcer / HRIS Analyst",
                "description": "Uses CS literacy to evaluate engineering talent or run people-analytics systems.",
                "skills": ["Technical Screening", "Sourcing", "HRIS", "Analytics", "SQL", "Communication", "Excel", "Documentation", "Git", "Research"],
            },
            {
                "title": "SEO / Growth Engineer",
                "description": "Combines technical web architecture, crawlability, and experimentation.",
                "skills": ["SEO", "Growth", "HTML", "CSS", "JavaScript", "Analytics", "A/B Testing", "Web Performance", "Python", "SQL"],
            },
            {
                "title": "UI/UX Designer",
                "description": "Designs usable interfaces, flows, and prototypes with research and design tools.",
                "skills": ["Figma", "User Research", "Wireframing", "Prototyping", "Usability Testing", "Interaction Design", "Design Systems", "Accessibility", "HTML", "CSS"],
            },
        ],
    },
]


def all_roles() -> List[Dict[str, Any]]:
    return [role for group in ROLE_GROUPS for role in group["roles"]]


def role_titles() -> List[str]:
    return [role["title"] for role in all_roles()]


def role_by_title(title: str) -> Dict[str, Any]:
    for role in all_roles():
        if role["title"].lower() == (title or "").lower().strip():
            return role
    return {}


def skills_for_title(title: str) -> str:
    return ", ".join(role_by_title(title).get("skills", []))
