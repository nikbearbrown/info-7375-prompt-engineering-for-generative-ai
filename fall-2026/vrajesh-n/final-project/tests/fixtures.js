// Fictional persona (Alex Rivera). Synthetic data only; no real person.
export const MASTER = {
  name: 'Alex Rivera', email: 'alex.rivera@example.com', phone: '555-0100', location: 'Boston, MA', links: 'github.com/example-alex',
  summary: 'Full stack engineer who builds Python and React products.',
  skills: ['Python', 'FastAPI', 'React', 'TypeScript', 'PostgreSQL', 'Docker', 'AWS'],
  experience: [
    { id: 'e1', company: 'Northwind Labs', title: 'Software Engineer Intern', dates: 'Jan 2026 - Sep 2026', location: 'Boston, MA', bullets: [
      { id: 'e1b1', text: 'Built a FastAPI service that streams answers to 300 internal users' },
      { id: 'e1b2', text: 'Cut page load time by 40% by moving React state into a cache' },
    ] },
    { id: 'e2', company: 'Contoso Data', title: 'Full Stack Engineer', dates: 'Jun 2023 - Jul 2024', location: 'Remote', bullets: [
      { id: 'e2b1', text: 'Designed PostgreSQL schemas for a lender matching engine with 30 rules' },
      { id: 'e2b2', text: 'Shipped Docker images to AWS with a CI pipeline' },
    ] },
  ],
  projects: [
    { id: 'p1', name: 'Shelf', stack: 'TypeScript, React', bullets: [{ id: 'p1b1', text: 'Wrote a browser extension that filters job listings by title' }] },
  ],
  education: [{ school: 'Example University', degree: 'MS Information Systems', dates: 'Sep 2024 - Dec 2026' }],
};

// A tailored resume that only selects and rewords master facts.
export const GOOD = {
  summary: 'Full stack engineer who builds Python and React products.',
  experience: [
    { id: 'e1', bullets: [{ src: 'e1b1', text: 'Built a FastAPI service streaming answers to 300 internal users' }, { src: 'e1b2', text: 'Cut React page load time by 40% with a cache' }] },
    { id: 'e2', bullets: [{ src: 'e2b1', text: 'Designed PostgreSQL schemas for a lender matching engine with 30 rules' }] },
  ],
  projects: [{ id: 'p1', bullets: [{ src: 'p1b1', text: 'Wrote a browser extension that filters job listings by title' }] }],
  skills: ['Python', 'FastAPI', 'React', 'PostgreSQL'],
};

export const clone = x => JSON.parse(JSON.stringify(x));

export const JOB = {
  id: 'gh:acme:1', source: 'boards', board: 'greenhouse', title: 'Software Engineer, New Grad', company: 'Acme', location: 'Boston, MA',
  posted: Date.now() - 3600e3, url: 'https://example.com/jobs/1',
  description: 'We build APIs in Python and FastAPI, a React front end, and run on AWS. 1+ years of experience.',
};
