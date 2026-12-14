# How requirements are split and keyed: the conventions in force

One place for the readings the project lead has decided, review after review
(2026-10-30 to 2026-12-06). The inspector's lens reads this file into its
prompt word for word (`inspector.lens_prompt`), so a reading decided here
reaches the agent that checks the runs. When a review decides something new,
write it here: the lens's prompt changes with it, and its hash is kept with
every reading.

`COUNT_GUIDE.md` is the guide of the blind hand count of 2026-10-30 and is
kept as it was; where the two differ, this file is the one in force.

An **item** is one line of the advert. The run splits it into
**requirements**; each has a **key** (what it asks for) and complementary
columns beside it: `level`, `years`, `extra` (context, examples, purpose).
Nothing an employer wrote is thrown away: what is not the key goes into a
column.

## Splitting: how many requirements an item holds

- One per thing in a list: `Experience with AWS, Azure or GCP` = 3.
- Names joined by `/` are separate: `MySQL/MongoDB/Redis` = 3; `Spring Boot/Cloud`
  = Spring Boot + Spring Cloud; `Oracle PL/SQL` = Oracle + PL/SQL (a role
  `Oracle PL/SQL developer` stays one).
- Skills sharing one plural noun split: `Analytical and problem-solving skills`
  = 2; `functional and regression testing` = 2. Adjectives before a singular
  noun are one: `Structured and project-based work` = 1.
- Lists of traits split, also under `working methods` or `thinking`:
  `Curious, open-minded, eager to learn` = 3; `Structured, analytical and
  solution-oriented working methods` = 3.
- Alternatives multiply: `Bachelor's or Master's in CS or Maths` = 4, the full
  cross-product.
- Coordinated verbs over a GENERIC object: one requirement per verb, each
  keeping the verb and the object: `designing and implementing complex
  solutions` = `designing complex solutions` + `implementing complex
  solutions`; `Facilitate governance reviews, steering committee meetings` keeps
  `Facilitate` before each. With a precise name the name wins and the verbs go:
  `building and maintaining CI/CD pipelines` = CI/CD. Two near-synonym verbs
  (understand / interpret / read) keep ONE, repeated before each object.
- Modes of one skill are one: `Excellent written and verbal communication` = 1.
- One per language: `Fluent German and English` = 2; `Fluent English, ideally
  German` = 2.
- `a passion for X and Y` = two passions.
- A list of areas after the object are requirements: `interpersonal skills and
  ease working with Business, IT, Security` = interpersonal / Business / IT /
  Security.
- Roles in alternative: the same role (same job noun, Developer = Engineer) is
  ONE (`Azure Cloud Architect, Lead Architect or Design Architect` = Cloud
  Architect); different roles are separate (`Data Engineer or Data Scientist` =
  2). `as software, ML or AI engineer` = 3 fields.
- Equivalent alternatives where any one suffices are one: school-leaving
  qualifications; a scope after `within` (`within operations or planning`).
  Tools and languages in alternative still count one each.

## What does not add a requirement

- `ideally`, `preferably`, `is a plus`, `preferred` qualify. A part marked
  optional is kept but NOT counted when it adds to a required part; an item
  optional as a whole still counts 1 and is marked optional. The requirement's
  text may keep `is a plus`; its KEY does not.
- `or a related field`, `or similar`, `or equivalent qualification`, `or another
  regulated domain` add nothing. `or equivalent experience` is a second route and
  counts.
- `including ...` and sub-topics are implied: one requirement, the sub-topics in
  `extra` (`concurrent Python: threading, multiprocessing, async` = Python).
- Qualities or methods after `with` say how, not what: `delivering solutions
  with high availability, resilience and performance requirements` = 1. Names
  after `with` are still requirements. `X, with experience Y` = X, the
  with-clause in `extra`.
- Aspects listed after a named product are the product: `SharePoint Online
  architecture, governance, ...` = SharePoint Online. A platform named before its
  services wins: `AWS with services like S3, Athena` = AWS.
- `incident, problem, change management using ServiceNow` = ServiceNow, one.

## Examples after a category (`such as`, `e.g.`, brackets)

- Named examples: the examples are the requirements, the category goes:
  `Scripting languages such as Python or Bash` = Python + Bash; `ERP systems
  such as SAP or Oracle` = 2; `databases (SQL/NoSQL)` = SQL + NoSQL.
- Common-noun examples: the category is the requirement, the examples go to
  `extra`: `Good editorial skills (procedures, reporting, documentation)` =
  Editorial skills. Exception: kinds of one thing repeat the head
  (`migrations (mail, endpoints, cloud)` = mail migrations / endpoint
  migrations / cloud migrations; testing (unit, integration) likewise).

## The key

- The key is the OBJECT, without `experience with`, `knowledge of`,
  `proficiency in`, `strong`, `understanding of`, years or level: `5+ years of
  strong Python experience` = Python. Years, level, how much it is wanted and
  context live in their own columns.
- A named technology wins over the activity, role or context around it, which
  go to `extra`: `Cloud engineering experience on Azure` = Azure; `SAP as a
  technical consultant` = SAP; `programming with Java` = Java; `Power BI
  dashboards` = Power BI. The vendor is never taken off a name.
- A frame over ONE word that names nothing alone stays: `admin skills`,
  `documentation skills`, `technical understanding`, `understanding of users`.
  Soft skills, names and activities still drop the frame (`communication
  skills` = communication).
- Attitude words (`passion for`, `interest in`, `keen eye for`, `motivation`,
  `confidence`) go when what follows means something alone: `Interest in AI` =
  AI; `keen eye for spotting patterns in data` = spotting patterns in data.
  They stay when what follows is too generic: `Passion for development`,
  `Desire to learn`, `Passion for New Business`.
- Praising and quality words go to `extra`: `popular`, `modern`, `scalable`,
  `large, heterogeneous and distributed ICT infrastructures` = ICT
  infrastructures; `analytical and creative problem-solving` = analytical +
  problem-solving. `production-grade` before AI is not a level.
- One soft skill, one name: work independently / autonomous / self-directed =
  autonomy; team player / collaboration / team spirit / work in a team =
  teamwork; analytical thinking / mindset = analytical skills; adapt to change
  = adaptability; `sense of responsibility` = responsibility; `High level of
  ambition and initiative` = Ambition + Initiative.
- `build reporting dashboards` and the like = Data visualization.
- `Object-oriented programming` stays whole. `Relational SQL` and `Relational
  database` stay whole and are NOT the soft skill `relational skills`.
- No leading or trailing preposition in a key (`on CPaaS`, `development for`).

## Languages and degrees

- A language key is `language: German`, whatever surrounds it.
- A degree key names the degree and the field: `education: Bachelor in Computer
  Science`, `education: Master (any field)`. Each degree is its own requirement:
  Master in X is not Bachelor in X. `Academic background in X, Y` = Degree in X +
  Degree in Y. A current student is `student` (`Currently enrolled in ...`,
  `Registered studies in ...`).
- An Italian `Diploma` is the school-leaving certificate and stays `Diploma`, not
  Degree (`Laurea` is a Degree).

## Translation

An item in another language is translated before it is split. Text left in
the original language, or translated into something that means another thing
(`Schnelle Auffassungsgabe` as `Quick View`), is an error.
