// Sample data for the demo account and the Replay model. Alex Rivera is a fictional person; every fact here is synthetic.
// DEMO_MASTER is what the master prompt should extract from DEMO_RESUME_TEXT: facts copied verbatim.
export const DEMO_RESUME_TEXT = `Alex Rivera
alex.rivera@example.com | (555) 010-0142 | Boston, MA | github.com/alexrivera-demo

SUMMARY
Software engineer who builds Python and React services, from API design to deployment.

SKILLS
Python, FastAPI, Django, React, TypeScript, JavaScript, Node.js, PostgreSQL, Redis, Docker, AWS, GitHub Actions, pytest, Git, Linux

EXPERIENCE
Software Engineer, Northwind Labs | Jan 2026 - Sep 2026 | Boston, MA
- Built a FastAPI service that streams answers to 300 internal users
- Cut page load time by 40% by moving React state into a cache
- Added pytest suites that raised test coverage from 52% to 81% on the billing service
- Moved nightly reports from cron scripts to a Redis queue, cutting failed runs from 9 a month to 1

Software Engineering Intern, Contoso Data | May 2025 - Aug 2025 | Remote
- Designed PostgreSQL schemas and 30 validation rules for a customer data import
- Shipped Docker images to AWS with a CI pipeline in GitHub Actions
- Wrote a TypeScript admin page used by 4 support agents to fix bad records

PROJECTS
Shelf | React, Node.js, PostgreSQL
- Book tracking app with search over 12,000 titles
- Deployed on AWS with Docker

EDUCATION
MS Computer Science, Example University | Sep 2024 - May 2026
BS Computer Science, Example State University | Sep 2020 - May 2024`;

export const DEMO_MASTER = {
  name: 'Alex Rivera', email: 'alex.rivera@example.com', phone: '(555) 010-0142', location: 'Boston, MA', links: 'github.com/alexrivera-demo',
  summary: 'Software engineer who builds Python and React services, from API design to deployment.',
  skills: ['Python', 'FastAPI', 'Django', 'React', 'TypeScript', 'JavaScript', 'Node.js', 'PostgreSQL', 'Redis', 'Docker', 'AWS', 'GitHub Actions', 'pytest', 'Git', 'Linux'],
  experience: [
    { company: 'Northwind Labs', title: 'Software Engineer', dates: 'Jan 2026 - Sep 2026', location: 'Boston, MA', bullets: [
      'Built a FastAPI service that streams answers to 300 internal users',
      'Cut page load time by 40% by moving React state into a cache',
      'Added pytest suites that raised test coverage from 52% to 81% on the billing service',
      'Moved nightly reports from cron scripts to a Redis queue, cutting failed runs from 9 a month to 1'] },
    { company: 'Contoso Data', title: 'Software Engineering Intern', dates: 'May 2025 - Aug 2025', location: 'Remote', bullets: [
      'Designed PostgreSQL schemas and 30 validation rules for a customer data import',
      'Shipped Docker images to AWS with a CI pipeline in GitHub Actions',
      'Wrote a TypeScript admin page used by 4 support agents to fix bad records'] },
  ],
  projects: [{ name: 'Shelf', stack: 'React, Node.js, PostgreSQL', bullets: ['Book tracking app with search over 12,000 titles', 'Deployed on AWS with Docker'] }],
  education: [
    { school: 'Example University', degree: 'MS Computer Science', dates: 'Sep 2024 - May 2026' },
    { school: 'Example State University', degree: 'BS Computer Science', dates: 'Sep 2020 - May 2024' },
  ],
};
