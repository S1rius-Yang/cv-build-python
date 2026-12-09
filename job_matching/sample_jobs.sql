PRAGMA foreign_keys=ON;
BEGIN IMMEDIATE;

CREATE TABLE IF NOT EXISTS sample_jobs (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sample_job_skills (
    job_id INTEGER NOT NULL REFERENCES sample_jobs(id) ON DELETE CASCADE,
    skill TEXT NOT NULL COLLATE NOCASE,
    PRIMARY KEY (job_id, skill)
);

INSERT INTO sample_jobs (id, title, description) VALUES
    (1, 'C++ Software Engineering Intern', 'Sample job: Fix small desktop application bugs and extend existing unit tests.'),
    (2, 'Data Analyst Intern', 'Sample job: Clean sample sales data and prepare weekly reports.'),
    (3, 'Frontend Developer Intern', 'Sample job: Build accessible forms and maintain responsive page layouts.'),
    (4, 'Backend Developer Intern', 'Sample job: Implement API endpoints and write integration tests.'),
    (5, 'QA Engineering Intern', 'Sample job: Write test cases and report reproducible defects.'),
    (6, 'IT Support Technician I', 'Sample job: Resolve basic device and connectivity tickets.'),
    (7, 'Junior Database Assistant', 'Sample job: Maintain small SQLite datasets and check data quality.'),
    (8, 'Web Accessibility Intern', 'Sample job: Check keyboard navigation and document accessibility findings.'),
    (9, 'Cloud Operations Intern', 'Sample job: Support deployments and check service logs.'),
    (10, 'Junior Data Engineer', 'Sample job: Prepare reliable scheduled imports for analytics.'),
    (11, 'Technical Writing Intern', 'Sample job: Write setup guides and update developer documentation.'),
    (12, 'Product Analytics Intern', 'Sample job: Summarize feature usage and prepare experiment reports.'),
    (13, 'UX Research Assistant', 'Sample job: Run usability sessions and summarize participant feedback.'),
    (14, 'Mobile Development Intern', 'Sample job: Implement and test basic Android screens.'),
    (15, 'Junior UI Developer', 'Sample job: Translate interface designs into reusable components.'),
    (16, 'Business Intelligence Intern', 'Sample job: Build dashboards and verify report totals.'),
    (17, 'Research Computing Assistant', 'Sample job: Process experiment data and maintain scripts.'),
    (18, 'Junior DevOps Assistant', 'Sample job: Maintain build notes and help automate development checks.'),
    (19, 'Software Test Automation Intern', 'Sample job: Extend automated browser checks and triage failures.'),
    (20, 'Machine Learning Intern', 'Sample job: Prepare training data and evaluate baseline models.'),
    (21, 'Junior Full-Stack Developer', 'Sample job: Build small application features across the browser and API.'),
    (22, 'Data Quality Associate', 'Sample job: Find inconsistencies and document rules for incoming records.'),
    (23, 'Embedded Systems Intern', 'Sample job: Run tests on development boards and document observed behavior.'),
    (24, 'Junior Web Content Specialist', 'Sample job: Update structured web content and check page accessibility.'),
    (25, 'Developer Tools Intern', 'Sample job: Improve scripts and working examples for local development.')
ON CONFLICT (id) DO NOTHING;

INSERT INTO sample_job_skills (job_id, skill) VALUES
    (1, 'C++'), (1, 'Git'), (1, 'Linux'),
    (2, 'SQL'), (2, 'Excel'), (2, 'Tableau'),
    (3, 'HTML'), (3, 'CSS'), (3, 'JavaScript'), (3, 'Accessibility'),
    (4, 'Python'), (4, 'REST APIs'), (4, 'SQL'), (4, 'Git'),
    (5, 'Test Planning'), (5, 'Git'), (5, 'Python'),
    (6, 'Windows'), (6, 'Networking'), (6, 'Technical Support'),
    (7, 'SQLite'), (7, 'SQL'), (7, 'Data Cleaning'),
    (8, 'Accessibility'), (8, 'HTML'), (8, 'CSS'), (8, 'Technical Writing'),
    (9, 'Linux'), (9, 'Docker'), (9, 'AWS'), (9, 'Git'),
    (10, 'Python'), (10, 'SQL'), (10, 'ETL'), (10, 'Git'),
    (11, 'Markdown'), (11, 'Technical Writing'), (11, 'Git'),
    (12, 'SQL'), (12, 'A/B Testing'), (12, 'Excel'), (12, 'Data Visualization'),
    (13, 'User Research'), (13, 'Usability Testing'), (13, 'Technical Writing'),
    (14, 'Kotlin'), (14, 'Android'), (14, 'Git'),
    (15, 'React'), (15, 'JavaScript'), (15, 'TypeScript'), (15, 'CSS'),
    (16, 'SQL'), (16, 'Power BI'), (16, 'Excel'),
    (17, 'Python'), (17, 'Linux'), (17, 'Data Cleaning'),
    (18, 'Git'), (18, 'Linux'), (18, 'Docker'), (18, 'CI/CD'),
    (19, 'JavaScript'), (19, 'Playwright'), (19, 'Git'), (19, 'Test Planning'),
    (20, 'Python'), (20, 'pandas'), (20, 'scikit-learn'), (20, 'Data Visualization'),
    (21, 'JavaScript'), (21, 'React'), (21, 'REST APIs'), (21, 'SQL'),
    (22, 'SQL'), (22, 'Excel'), (22, 'Data Cleaning'),
    (23, 'C'), (23, 'C++'), (23, 'Linux'), (23, 'Debugging'),
    (24, 'HTML'), (24, 'Markdown'), (24, 'Accessibility'),
    (25, 'C++'), (25, 'Git'), (25, 'Technical Writing'), (25, 'Python')
ON CONFLICT (job_id, skill) DO NOTHING;

COMMIT;
