from pathlib import Path

DATA_DIR = Path("data/sample_resumes")
JD_DIR = Path("data/job_descriptions")

DATA_DIR.mkdir(parents=True, exist_ok=True)
JD_DIR.mkdir(parents=True, exist_ok=True)

# 1. Sample Job Description
jd_content = """Role: Senior Backend Engineer (Python / Distributed Systems)
Key Requirements:
- 5+ years building backend microservices with Python (FastAPI/Django).
- Experience with Kafka/RabbitMQ and high-throughput distributed data pipelines.
- Deep expertise in PostgreSQL optimization, indexing, and schema design.
- Hands-on deployment with Docker, Kubernetes, and AWS (ECS/EKS).
- BS/MS in Computer Science or equivalent technical field."""

(JD_DIR / "senior_backend_dev.txt").write_text(jd_content, encoding="utf-8")

# 2. 10 Sample Candidate Resumes (Ranging from Strong Match to Reject)
candidates = [
    (
        "01_Alice_Smith_Senior_Backend.txt",
        """Alice Smith
Email: alice.smith@email.com | Location: Remote
Summary: Senior Backend Engineer with 6+ years specializing in Python microservices and distributed event streams.

Work Experience:
- Staff Engineer at CloudScale (2021 - Present):
  * Architected Kafka event streaming pipelines processing 40,000 req/s with sub-50ms latency.
  * Migrated monolithic services to FastAPI microservices deployed on AWS EKS with Kubernetes and Docker.
  * Optimized PostgreSQL query execution plans, reducing database latency by 35%.
- Backend Developer at DataCore (2018 - 2021):
  * Built high-throughput REST APIs using Django and PostgreSQL with Redis caching layers.

Education & Skills:
- BS in Computer Science, State University (2018)
- Python, FastAPI, Django, Kafka, Redis, PostgreSQL, Docker, Kubernetes, AWS EKS"""
    ),
    (
        "02_Bob_Jones_Junior_Dev.txt",
        """Bob Jones
Email: bobby.j@email.com | Location: Austin, TX
Summary: Junior Web Developer with 1 year of programming experience.

Work Experience:
- Junior Developer at WebStudio (2023 - Present):
  * Created basic landing pages and internal dashboards using Flask and SQLite.
  * Wrote basic HTML/CSS and JavaScript client components.

Education & Skills:
- Self-taught / 12-week Fullstack Web Bootcamp (2023)
- Python, Flask, HTML, CSS, JavaScript, SQLite, Git"""
    ),
    (
        "03_Charlie_Brown_Fullstack.txt",
        """Charlie Brown
Email: cbrown@tech.com | Location: Chicago, IL
Summary: Fullstack Engineer with 4 years of experience across React and Python APIs.

Work Experience:
- Fullstack Developer at FinApp (2020 - Present):
  * Built customer-facing React portals and Node.js microservices.
  * Maintained auxiliary FastAPI services communicating with PostgreSQL databases.
  * Containerized services with Docker and setup GitHub Actions CI/CD pipelines.

Education & Skills:
- BS in Information Technology (2020)
- JavaScript, React, Node.js, Python, FastAPI, PostgreSQL, Docker"""
    ),
    (
        "04_Diana_Prince_DevOps_Backend.txt",
        """Diana Prince
Email: diana.p@cloudops.io | Location: Seattle, WA
Summary: Backend & Cloud Infrastructure Engineer with 5 years building resilient microservices.

Work Experience:
- Senior Cloud Engineer at StreamLine (2019 - Present):
  * Built distributed APIs using FastAPI and Go for telemetry ingestion.
  * Managed production Kubernetes clusters (EKS) across multi-region AWS infrastructure.
  * Implemented Kafka topics and managed automated PostgreSQL database failover replication.

Education & Skills:
- MS in Computer Science, Tech University (2019)
- Python, FastAPI, Go, Kubernetes, AWS, Kafka, PostgreSQL, Terraform, Docker"""
    ),
    (
        "05_Evan_Wright_Data_Engineer.txt",
        """Evan Wright
Email: ewright@datascience.net | Location: Boston, MA
Summary: Data Engineer with 3 years building ETL and batch data pipelines.

Work Experience:
- Data Engineer at DataMetrics (2021 - Present):
  * Engineered data ingestion pipelines using Python, PySpark, and Snowflake.
  * Built lightweight FastAPI endpoints to serve offline analytics models.

Education & Skills:
- MS in Data Science (2021)
- Python, PySpark, SQL, Snowflake, FastAPI, Airflow, Docker"""
    ),
    (
        "06_Fiona_Gallagher_Django_Dev.txt",
        """Fiona Gallagher
Email: fiona.g@devs.org | Location: Denver, CO
Summary: Backend Engineer with 5 years developing Python Django web applications.

Work Experience:
- Senior Python Developer at E-Shop Global (2019 - Present):
  * Designed complex relational schema structures and tuned PostgreSQL query indexing.
  * Integrated Redis distributed caching, improving page load speeds by 40%.
  * Deployed services via Docker to AWS EC2 instances.

Education & Skills:
- BS in Software Engineering (2019)
- Python, Django, PostgreSQL, Redis, Celery, Docker, AWS EC2"""
    ),
    (
        "07_George_Clark_Frontend_Specialist.txt",
        """George Clark
Email: gclark@designui.io | Location: New York, NY
Summary: Senior Frontend Engineer with 5+ years building modern web UIs.

Work Experience:
- Lead Frontend Engineer at UIWorks (2019 - Present):
  * Built high-performance web applications using React, Next.js, and TypeScript.
  * Integrated Tailwind CSS design system across web properties.

Education & Skills:
- BA in Graphic Design (2019)
- TypeScript, JavaScript, React, Next.js, Tailwind CSS, Redux, Figma"""
    ),
    (
        "08_Hannah_Abbott_Mid_Backend.txt",
        """Hannah Abbott
Email: habbott@codelab.co | Location: Atlanta, GA
Summary: Backend Developer with 2.5 years of API development experience.

Work Experience:
- Backend Engineer at CodeLab (2022 - Present):
  * Developed internal CRUD microservices using FastAPI and SQLAlchemy.
  * Implemented Docker containers for local developer setups.

Education & Skills:
- BS in Computer Science (2022)
- Python, FastAPI, PostgreSQL, SQLAlchemy, Docker, Git"""
    ),
    (
        "09_Ian_Malcolm_System_Architect.txt",
        """Ian Malcolm
Email: dr.ian@systems.edu | Location: San Francisco, CA
Summary: Distributed Systems Architect with 8+ years building high-scale backends.

Work Experience:
- Principal Engineer at OmniSystems (2016 - Present):
  * Architected fault-tolerant distributed backends using Python, Rust, and Apache Kafka.
  * Managed large-scale Kubernetes deployments across AWS and GCP.
  * Handled multi-terabyte PostgreSQL and DynamoDB clusters.

Education & Skills:
- PhD in Computer Science, MIT (2016)
- Python, Rust, Kafka, Distributed Systems, Kubernetes, AWS, GCP, PostgreSQL"""
    ),
    (
        "10_Julia_Roberts_QA_Engineer.txt",
        """Julia Roberts
Email: jroberts@quality.org | Location: Raleigh, NC
Summary: QA Automation Engineer with 4 years building automated test frameworks.

Work Experience:
- QA Automation Lead at TestPro (2020 - Present):
  * Developed automated API and UI testing frameworks in Python using PyTest and Selenium.
  * Maintained CI/CD automated test verification pipelines in GitLab.

Education & Skills:
- BS in Information Systems (2020)
- Python, PyTest, Selenium, CI/CD, Postman, Docker, Git"""
    )
]

for filename, content in candidates:
    (DATA_DIR / filename).write_text(content.strip(), encoding="utf-8")

print(f"Generated sample Job Description in: {JD_DIR}")
print(f"Generated {len(candidates)} sample candidate resumes in: {DATA_DIR}")