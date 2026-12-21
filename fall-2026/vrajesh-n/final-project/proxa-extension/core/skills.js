// C8b (docs/CONTRACT.md): a fixed list of technical skills, used only to name what a posting asks for that the master
// does not show. Each entry is [name, ...aliases]; a skill counts as shown when the master has the name or any alias.
// Never used to add anything to a resume (C1). The extension keeps a byte-for-byte copy (tests/job-panel.test.js).
export const SKILLS = [
  // Languages
  ['Python'], ['Java'], ['JavaScript', 'ECMAScript'], ['TypeScript'], ['Go', 'Golang'], ['Rust'], ['C++', 'Cpp'], ['C#', 'CSharp'],
  ['Kotlin'], ['Scala'], ['Ruby'], ['PHP'], ['Elixir'], ['Erlang'], ['Haskell'], ['Clojure'], ['Dart'], ['Objective-C'],
  ['SwiftUI'], ['Perl'], ['Lua'], ['Bash', 'Shell scripting'], ['PowerShell'], ['SQL'], ['MATLAB'], ['Solidity'], ['WebAssembly', 'Wasm'],
  // Front end
  ['React', 'React.js', 'ReactJS'], ['Next.js', 'NextJS'], ['Vue', 'Vue.js', 'VueJS'], ['Nuxt'], ['Angular', 'AngularJS'], ['Svelte', 'SvelteKit'],
  ['Redux'], ['HTML', 'HTML5'], ['CSS', 'CSS3'], ['Sass', 'SCSS'], ['Tailwind', 'Tailwind CSS', 'TailwindCSS'], ['jQuery'], ['Webpack'], ['Vite'],
  ['React Native'], ['Flutter'], ['Electron'], ['Storybook'],
  // Back end and frameworks
  ['Node.js', 'NodeJS'], ['Express.js', 'ExpressJS'], ['NestJS'], ['Deno'], ['Django'], ['Flask'], ['FastAPI'], ['Spring Boot', 'Spring Framework'],
  ['Ruby on Rails', 'Rails'], ['Laravel'], ['ASP.NET', '.NET', 'dotnet'], ['GraphQL'], ['gRPC'], ['RESTful', 'REST API', 'REST APIs'],
  ['WebSockets', 'WebSocket'], ['OAuth'], ['Microservices'], ['Celery'],
  // Data stores and data
  ['PostgreSQL', 'Postgres'], ['MySQL'], ['SQLite'], ['MongoDB', 'Mongo'], ['Redis'], ['DynamoDB'], ['Cassandra'], ['Elasticsearch', 'OpenSearch'],
  ['Snowflake'], ['BigQuery'], ['Redshift'], ['ClickHouse'], ['Neo4j'], ['Supabase'], ['Firebase'], ['Prisma'], ['SQLAlchemy'],
  ['Kafka', 'Apache Kafka'], ['RabbitMQ'], ['Apache Spark', 'PySpark'], ['Airflow', 'Apache Airflow'], ['dbt'], ['Pandas'], ['NumPy'], ['Hadoop'], ['Flink'],
  // Cloud and infrastructure
  ['AWS', 'Amazon Web Services'], ['GCP', 'Google Cloud'], ['Azure'], ['Docker'], ['Kubernetes', 'K8s'], ['Terraform'], ['Ansible'], ['Helm'],
  ['Pulumi'], ['CloudFormation'], ['AWS Lambda'], ['EC2'], ['S3'], ['ECS'], ['EKS'], ['Serverless'], ['Nginx'], ['Linux'], ['Unix'],
  ['Vercel'], ['Heroku'], ['Cloudflare'],
  // Delivery and tooling
  ['Git'], ['GitHub Actions'], ['GitLab CI'], ['Jenkins'], ['CircleCI'], ['CI/CD'], ['Argo CD', 'ArgoCD'], ['Prometheus'], ['Grafana'], ['Datadog'],
  ['OpenTelemetry'], ['Sentry'],
  // Testing
  ['pytest'], ['Jest'], ['Vitest'], ['Mocha'], ['Cypress'], ['Playwright'], ['Selenium'], ['JUnit'],
  // Machine learning
  ['PyTorch'], ['TensorFlow'], ['scikit-learn', 'sklearn'], ['LangChain'], ['Hugging Face', 'HuggingFace'], ['OpenCV'], ['LLM', 'LLMs'], ['RAG'],
];
