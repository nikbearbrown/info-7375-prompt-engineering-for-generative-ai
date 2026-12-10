# Final Project — Brief

**Date:** December 10, 2026
**Author:** Swathi Baba Eswarappa

## 1. The need
As an international student looking for full-time jobs, I spend a lot of time checking whether employers have sponsored international candidates in the past. It is difficult to find reliable information, and checking each employer manually takes a lot of time. This system compares job postings with the employer's past public Labor Condition Applications (LCAs) filed with the Department of Labor (DOL), and shows me where they agree or disagree, so I can review the evidence myself. The job postings come from a dated public snapshot that includes the employer name and job title. These are not live listings, so I cannot confirm whether the jobs are still open. I want to make this process easier while keeping the information reliable.

## 2. Who owns it
I own this project and am responsible for its decisions, testing, verification and final results. Only I can approve, refuse or defer what the system proposes.

## 3. Who is affected
International students and other job seekers could make wrong decisions based on incorrect matches. Employers could also be wrongly associated with another company's filing history. Employers' LCA data is public, but they did not consent to this tool. An employer could report an incorrect match and provide evidence of its correct legal identity. I would review the evidence and record any correction without deleting the original decision. Contact and attorney names are removed before saving the extracted data, and only the columns on the keep-list are stored.

## 4. What success looks like
At least 36 of 40 held-out employer cases are classified correctly, meaning the system's answer (match, no match or ambiguous) agrees with my own labels, which I make before the system runs. The system sends ambiguous or suspected wrong-entity matches to the human gate. I review the evidence and approve a verified match, refuse a wrong match, or defer it if I don't have enough information. Every decision is recorded. No employer inherits another employer's filing history. The first held-out result is saved and never overwritten, even after fixes.

## 5. What it is not for
This system is not meant to provide legal or immigration advice or guarantee that an employer will sponsor a candidate. Past filing history does not mean that a current job offers sponsorship. A certified LCA does not mean that a visa was approved, someone was hired, or a job is currently available. It only provides evidence of a past filing.

## 6. What would make it inappropriate
The system should not be relied on when there is insufficient evidence, uncertainty about the employer's legal identity or occupation, or when outdated filing information is being used to make claims about current sponsorship eligibility.
