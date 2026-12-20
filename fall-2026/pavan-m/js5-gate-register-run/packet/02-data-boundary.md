# Data boundary

I classified the project's data as public, derived, synthetic, or personal, and documented where it is stored, how long it is retained, and how it should be deleted. The real résumé is never copied into the repository, and the personal `APPROVAL.json` stays outside Git; I also recorded that I manually entered Alex's fictional fields into claude.ai, which is a data-out path.

The JS1 contract adds an identity check requiring an `@example.com` email and a `555-` phone number, while secrets must stay in environment variables. The labels reflect my own judgment, as documented in REGISTER.md; I have not identified a specific university data-classification policy that these labels implement.

- [REGISTER.md §1 Data](../REGISTER.md)
- [JS1 CONTRACT.md (Refuses; revisions)](../../js1-contract-and-watch/CONTRACT.md)
- [JS1 README](../../js1-contract-and-watch/README.md)
