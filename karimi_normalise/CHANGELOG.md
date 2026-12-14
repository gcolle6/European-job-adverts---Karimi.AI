# Changelog — rules and dictionary

One line per change that can change an output. `RULES_VERSION` lives in
`versions.py`; a dictionary's version is in its `manifest.json`. A change to
the rules without a line here and a new fingerprint fails the build.

Format: version · date · what changed · how it was measured.

## Rules

- **0.1.0** · 2026-11-04 · first library version. Rules as in `karimi/`
  on this date, including P10–P15 (`New project/PATTERNS.md`). Measured:
  138/138 pattern cases; parity with the batch 97.8% of items identical on
  100 dev postings — every difference read was the batch predating P10–P15.
  Still unreleased, added the same day: `process()` (one call, with the
  run report) and `TranslationCache` (batch's cache format). Rules unchanged.
  Then: the translator is the caller's choice (`must_have_english`, a
  `translator` function, opus-mt by default; `translated_by` on every
  requirement); a title is also found as a spelling variant of a known role
  (`normalise_title.variants`, the batch's own variants); `non_cercato` when
  the embedding is not installed; base install plus `[translate]`, `[embed]`. Then (2026-11-05): `match_via` on every
  requirement, the known core it was placed by, so a check can show both
  sides of a similarity decision. Rules unchanged.
- **0.2.0** · 2026-11-07 · the item is cleaned before it is read
  (`requirements.clean_item`): a bullet or list number, doubled spaces and
  one closing `.`/`;`/`,` are removed, and an item with NO capital at all
  gets its language's capitals back (`Dictionary.casing`: English from the
  dictionary's cores, other languages from the employers' items in
  `casing.json`, `New project/build_casing.py`). A known core is also found
  in other capitals (`Dictionary._folded`). Why: `New project/invariance.py`
  on 1,070 dev items — the whole item in lower case changed the output of
  41.9% of items (English 37.7%), a bullet and a full stop 6.7% (other
  languages 17.7%). Measured after: lower case 6.2% (English 2.7%, other
  languages 12.6%: still above the 5% fixed beforehand, through the
  translator); bullet, full stop, spaces, order 0.0%; titles 0.0%. Parity
  with the batch 99.4% of 1,533 items (was 100%): the 9 differences are
  Swedish items losing their full stop before translation and all-lower-case
  French items getting a first capital, as intended.
- **0.3.0** · 2026-11-10 · from the first real trial (Chiara, 2026-11-09, 10
  adverts read row by row) and the duplicates the site's explorer showed.
  *Grouping* (the user's calls of 2026-11-10): a requirement is grouped on its
  object alone — `Experience with Python`, `Knowledge of Python`, `Python
  skills` are one group, `python`; how it was asked stays in `head_group`.
  Languages and degrees keep a space of their own (`space`): a new head group
  `education`, `MSc / PhD / Degree in Physics` -> `education: Physics` with the
  level in a new column `degree`. *Splitting*: two frames over one object are
  one (`Solid knowledge and use of SQL`); the category before a list of names
  is not a requirement of its own (`frameworks like Spark, ...`, also in
  brackets); a bracket describing an ecosystem is dropped; languages after
  `in combination with` and full language clauses split; `both Windows and
  Linux` splits; bare traits split (`Reliable, proactive, and self-motivated`);
  roles in alternative after `experience as` and purposes after `<name> for`
  stay one; `their` pointing back keeps an item whole; `to` + verb is not the
  head (`Willingness to acquire knowledge in Angular`); `ideally Excel, Qlik`
  is kept and marked optional, so not counted beside what it qualifies.
  *Normalisation*: `Multi-year`, `related`, `overall`, `ideally` are not the
  object; a name after the preposition is (`programming knowledge in Python`
  -> Python); `proficient`, `familiar`, `use of`, `abilities` are frames; one
  key per language whatever surrounds it (`English (B2)`, `level of English`,
  `communication in English`, `German is a plus`), CEFR level to `level_words`;
  a closed list of product spellings (`ALIASES`: Golang, PowerBI, MS Office,
  Microsoft Azure, ...); a bracketed example goes to `extra`; debris (`of`,
  `You have`, `Senior-level`) is empty. Groups whose cores differ only by case,
  hyphen, plural or British spelling are joined in the batch
  (`normalise_req.canon`) and found by lookup. New output `req_name`, the
  readable name. Measured: pattern cases 138/138 (9 key cases rewritten to the
  new keys); `ideally` + names is optional and not counted, `ideally` + a
  language counts (`Fluent English, ideally German` = 2, the user's call of
  2026-11-11); blind count exact 78.0%, unchanged; parity with the
  batch 99.4% of 1,533 items; the explorer's duplicate entries 49 -> 7 (835 ->
  804 requirements; `English` 3,562 -> 5,777 adverts); Chiara's run re-done:
  19 of 83 items split differently, known requirements 110 -> 123. ⚠️ Wrong merges are now barely measured: the
  labelled pairs were drawn inside one head group, and only 1 requirement
  merge pair still occurs in the output (was 14). Needs a new labelled draw.
  Then (2026-11-11, same version, unreleased): the **curator agent**
  (`curator.py`). At the end of every run it proposes, for each requirement the
  run could not place, a known requirement it is a spelling of (a vendor in
  front, a version or a lower-case generic word after, an acronym in
  brackets); the check's judge decides; resolved joins are read by the API
  within five minutes, marked `match_by = curator`, and the dictionary version
  reads `0.2.0+a<n>`. It only joins a spelling to an existing group, never
  makes or merges groups; a person can overrule (`python -m
  karimi_normalise.curator --reject`). Measured on the dictionary's own
  cores: the first detectors proposed 1,257 joins with obvious errors
  (`Information Technology` -> `Information`, `ISO 27001` -> `ISO`); tightened
  to 385. Two samples of 40 put to the real judge: it agreed with 38 and 39,
  and reading them 3 and then 1 were wrong (`Oracle RDBMS` -> `RDBMS`, since
  excluded). The judge passes nearly everything here, so precision rests on
  the detectors.
- **0.3.1** · 2026-11-11 · degrees in alternative with ONE field share it:
  `MSc or PhD in Physics` -> `MSc in Physics`, `PhD in Physics` (was `MSc`
  and `PhD in Physics`, since 0.2.0; with a list of fields the cross product
  was already right). Found in the first test call of the deployed 0.3.0.
  Same dictionary (0.2.0): the cores it now makes were already known.
- **0.4.0** · 2026-11-11 · each degree is its own requirement, the user's
  call reversing 0.3.0: `Master in Business` and `Bachelor in Business` are
  two groups, `education: Master in Business`, and every spelling of one
  degree is that degree (`MSc`, `M.Sc.`, `Master's` -> Master; `Doctorate` ->
  PhD; a degree with no level stays `Degree in ...`). The level is still in
  `degree`. Needs dictionary 0.3.0. Measured: pattern cases 138/138, blind
  count 78.0%, parity with the batch 99.4%.
  Then (2026-11-13): a run under the smallest reference size (10 postings)
  gets grey signals, which no longer colour it — the one-posting test of
  11/11 was red for one one-word requirement in nine. The site reads older
  history lines the same way (`dashboard._too_small`). Outputs unchanged.
- **0.4.1** · 2026-11-13 · degrees read right. Found reading the API test
  of that day by hand, then counted on the batch with the new inspector
  agent (`errors.degree_flag`): 1,782 atoms flagged under 0.4.0, 362 under
  0.4.1 on the same items. Fixed: `A Bachelor's or Master's degree in X, Y`
  (the article cost the Bachelor its noun: `A Bachelor's X`, not a degree);
  three or more degrees (`Bachelor's, Master's or PhD in X, Y`); the Dutch
  `Bachelor of Master` and `of gelijkwaardig`; `Bachelor of Science in X` is
  `Bachelor in X`; a degree inside the field (`Degree of Master of
  Science`); `or equivalent qualification` after a degree is not a second
  requirement (equivalent alternatives = 1, the user's 2026-10-30
  convention; an equivalent EXPERIENCE still is one); a degree `with` or `+`
  an experience is two; the French `Bac+N` is a degree (3 = Bachelor, 4–5 =
  Master, 8 = PhD, a range at its lowest step; also the translator's
  `Bachelor's degree+5`); `Master's degree X` with no `in`; `Master's
  student`; a bracket naming only kinds of school is dropped; `Maîtrise de
  X`, which the translator wrote `Master's degree in X`, is command of X
  (`atomise.repair_translation`, called by both batch and library). Needs
  dictionary 0.3.1.
  Then (2026-11-15, rules unchanged): the **publisher** (`explore.py`). The
  site's explorer was built once from the August export and committed by
  hand; now every run whose check passes adds its adverts, and the check job
  rebuilds it, served open at `/v1/explore`. A run passes when its judge is
  trusted and within its reference and no splitting signal is out of range;
  coverage signals do not block (new adverts are what should come in).
  Inside a run, optional requirements, broken splits, requirements with no
  topic, degrees the inspector flags and generic words are left out, and the
  export's adverts are counted by the same rule. An advert sent twice counts
  once (a hash of its id). Stored: hashes and counts, no text. Measured on the
  export alone against the published explorer: 15,655 adverts (was 15,656),
  809 requirements shown (was 813): out are `Bachelor's degree` and
  `Master's degree` with no field, read as no degree, and `Additional
  languages are a plus`; `German` 1,335 -> 1,145 adverts, `French` 763 ->
  600, since `German is a plus` is optional (the 2026-10-30 convention).
  Leaving out every item kept whole was tried and dropped: it took
  `Written and verbal communication skills` (359 adverts) and 62 more off.
- **0.4.2** · 2026-11-15 · from the first batch of new postings (1,000
  adverts sent through the API as an outside caller, 2026-11-15). Cases taken
  from batch 1 only; batch 2, unseen, measures. *Degrees*: names the rules did
  not know (`BS`, `MS`, `BA/BS`, `B.E.`, `B.Tech`, `M.Tech`, `MCA`, `BBA`,
  `associate's degree`, the Dutch `HBO` and `WO`; `BS`, `MS`, `WO` in
  capitals only, so `MS Office` stays a product); words in front of degrees in
  alternative (`Relevant bachelor's or master's degree in X` was `Relevant
  bachelor's X`); `or relevant/related experience` and `or experience` after a
  degree are a second route, as `or equivalent experience` was (it was glued
  into the field: `Bachelor in or relevant experience`); `or other relevant
  advanced degree` counts once; `, Master's preferred` closing a degree item
  is its own atom; a degree with its fields in a bracket (`Bachelor's degree
  preferred (Engineering, CS)`) is crossed with them; a degree `and` or right
  before years of experience is two (`Master's degree 2–3 years of ...`);
  `Bachelor's degree required in X`, `, or equivalent in X`, `, preferably in
  X`, `with specialisation in X`; `HBO work and thinking level`, the
  translator's `HBO werk- en denkniveau`, is one degree; `Bac+4/5` student;
  two spellings of one degree are one (`Bachelor's / Undergraduate`).
  *How much it is wanted* is not the requirement: `is a plus`, `preferred`,
  `desirable`, `would be an advantage` closing an atom are taken off before it
  is read (`normalise_req.strip_optional`); 100 cores in batch 1 still carried
  them (`Python is a plus`, `German is strongly preferred` not read as German).
  An atom closing on a bare `preferred` or `a plus` is optional
  (`atomise.nice_to_have`), except inside a bracket that names something
  (`cloud infrastructure (AWS preferred)` stays required).
  *Two dead patterns*: the 0.4.1 patches went through a shell heredoc, which
  turned `\b` into a backspace in two places, so `Master's student` was never
  a student and the guard on `Master's degree X` never stopped anything
  (`Master in and relevant experience`). `tests/test_rules_042.py` now fails on
  any control character in a rule source.
  *Languages the batch never met*: Chinese goes to opus-mt-zh-en, Japanese and
  Polish, Czech, Lithuanian, Romanian, Hungarian, Slovene, Croatian and the
  rest to opus-mt-mul-en, chosen by their letters (`translate.script_code`)
  and, for an item with none, by its posting's. Batch 1 left 134 Chinese and
  Japanese and ~60 such items untranslated, nearly all `nuovo`. Read on those
  193 items: zh-en clearly better than mul-en on Chinese; ja-en invents
  sentences, so Japanese goes to mul-en; mul-en right on about three in four of
  the others, with errors a reader catches (`niezawodność`, reliability, as
  `inefficiency`). Not measured against labels.
  Measured on batch 1, split and decomposition only: inspector flags 69 -> 8
  (the detector itself extended to the new names, `errors._DEGREE_OPENS_RE`),
  optional words left in a core 100 -> 6, 2.0% of items change; every change
  read. Pattern cases 138/138.
  *The curator* (not a rule source, same day): it joined `IT platforms` ->
  `IT`, `SAP EAM` -> `EAM` and `AWS MLOps engineering` -> `MLOps
  engineering`, by taking a vendor or a generic word off in front of a
  category. Now a closed list of categories (`EAM`, `MLOps`, `CRM`, ...) is
  never shortened and a vendor must be a whole name; of the 10 joins made so
  far only those 3 are no longer proposed. They are annulled with `curator
  --reject`.
  *The batch's own language choice* (found by parity, same day):
  `translate_must_have.py` kept a copy of which language and which model, so
  when the library learnt the letters above the batch did not — 866 of 93,068
  items (0.9%) the API translates were kept as written, 105 Polish ones went
  through the Romance model, and parity fell 99.4% -> 98.9%. The batch now
  calls `translate.item_code` and `translate.model_for`; a test compares the
  decision, not only the tables (`test_batch_decides_the_language_as_the_library_does`).
  Then (2026-11-16, rules unchanged): the **archivist** (`archivist.py`) and a
  wider **inspector**. Batch 1's optional tails and untranslated items were
  found by hand: no agent looked for them. The inspector now also flags
  `optional_tail`, `optional_head` (`Desirable experience in design` read as
  `Desirable`, still open), `untranslated` and `translation_failed`, read off
  the output so it does not share the translator's blind spots. The archivist
  keeps every kind found so far in `error_catalogue.json` (cause, fix, guard,
  the residual a fix left) and reads each run's counts against it: fixed in a
  later version, residual, back above 3x the residual (yellow), or open, for
  which it drafts the failing test; a person approves. Batch 1: under 0.4.1
  232 untranslated, 111 tails, 69 degrees, 13 failed translations; under 0.4.2
  12, 0, 8 and 2, recorded as the residuals.
  Then the **explorer** (`explorer.py`), the user's call after measuring two
  models (`New project/score_explorer.py`, prompt x1): on batch 1 Gemini 3.5
  Flash and Qwen3-14B both found 40 of 40 known errors (named with the
  catalogue's id 97.5% and 90%); against the hand counts both were right on
  33% of their split flags, under the 60% bar, so the blind half was not run
  and the explorer never counts. Gemini's flags on items no detector flagged
  read about two in three real. With `KARIMI_EXPLORER=vertex` the check sends
  30 items the inspector found nothing in to Gemini on Vertex AI's EU
  multi-region (the only place this project reaches a Gemini model), groups
  the problems into kinds, and reports known ones by catalogue id and new ones
  as candidates; a kind's title is withheld from the site when it repeats
  three words of an item. Never a light. From its first readings, five kinds
  entered the catalogue as open with a detector (`optional_marker_unknown`,
  `required_left`, `or_similar_left`, `level_left`,
  `degree_higher_education`) and two without (`broken_fragment`,
  `list_not_split`). Prompt x2 adds one line (judge the key, not the
  employer's words), after x1 flagged `is a plus` kept in an atom whose key
  was clean.
  Then the explorer's new kinds are **decided on the Metrics page** by the
  project lead (the user's call): a Google sign-in, which the API checks
  (`/v1/admin`: Google's signature, our OAuth client, a verified email in
  `KARIMI_ADMIN_EMAILS`); only there are the cases, the adverts' text, shown.
  A decision goes to `archivist/decisions.jsonl` (append-only): a confirmed
  kind joins the catalogue as open with no detector until one is written and
  measured (`archivist.catalogue_with`); a turned-down kind is offered back to
  the model as known, so it is named, not proposed again. Who decided never
  reaches the public page.
  Then **the colour follows errors** (the user's call, after batch 2 came out
  red on dictionary coverage alone while its judge was green). A run's colour
  is the check's `error_estimate`: the inspector's flags plus, for the
  decisions taken by similarity, the judge's share rejected times the share
  placed that way, over the requirements; green under 3%, yellow to 6%, red
  above, fixed before any run was read with them. The novelty signals
  (coverage, translation) carry no colour (`info`, with `unusual` and its
  side) and go to `novelty`; the split's shape signals are yellow at most;
  the judge's test against its reference stays in the detail. Older history
  lines are read again by the same rule (`dashboard._colour_rule`). The
  publisher lets a run in unless its estimate is red (a shape no longer
  blocks: batch 2 was kept out at 2.0264 requirements per item against
  2.0253). Batch 2 under the new rule: about 4.4% estimated wrong, yellow.
  Then **a person's review** (`review.py`, 2026-11-17): the error estimate
  leaves out splitting errors and unnamed kinds, so no run could say "X
  errors". The project lead, signed in, reads 100 items drawn at random from a
  run (seeded by the job, kept), without the agents' verdicts, and marks each
  correct or incorrect with a note; from 50 on it can be sent, and sent again
  with more. The site shows the share wrong with its Wilson interval, whether
  the items were taken in order, and the inspector against it (precision,
  recall) beside the check's estimate. Items and notes stay in the store.
  And **the curator never takes a vendor off** (the user's call, 2026-11-16):
  `vendor_prefix` is gone after `Google Studio` -> `Studio` and `AWS
  GuardDuty` -> `GuardDuty`, both passed by the judge; `curator --reject-detector
  vendor_prefix` overrules every join it made. A join also needs the known core
  to be the form itself or its plural, and an acronym has none: `SAP IDM` had
  reached `IDMS` through the lookup's plural fold (the fold itself, in
  `canon`, is an open rule for 0.4.3).
- **0.4.3** · 2026-11-17 · every error the agents found in batch 2 of the new
  postings, under the user's process of that day: each batch's errors are all
  fixed, and taught to the agents, before the next batch measures. Batch 2 is
  now development; batch 3 measures. *How much it is wanted*: the translator's
  `appreciated`, `valued`, `welcome`, `desired`, `of advantage` and a bare
  `Advantage` (`SAP Advantage`, from `von Vorteil`), `an express/added plus`,
  `, but not required`, a marker before a bracket of examples, and a marker
  opening the atom (`Desirable experience in design` was `Desirable`; also
  `Desired`, `Bonus points for`), which also makes it optional. *How it is
  asked*: a closing `required`, `mandatory`, `a must` is taken off and the
  requirement still counts; not after `if`, `when`, `as`, `where`. *Words that
  add nothing*: `or similar (role)`, `or equivalent (tools)` closing a
  requirement; on a list the `or` becomes the comma it replaced (`Ansible,
  Terraform or similar` = 2). A level after a name goes to the level column
  (`Python Advanced`, not `Visual Basic`). *Degrees*: `L3`, `Master 2`,
  `BSE`, `Baccalaureate`, `triennial degree`, `MBO`; `Bac + 3`; `course`;
  `strongly preferred`, `minimum`, `towards` before the field; a bracket after
  a bare degree; `HBO X` with no preposition; `or equivalent`, `or engineering
  school`, `or higher`, `from an accredited institution` after a degree add
  nothing; two degrees of different levels joined by `/` are alternatives;
  `X required, Y preferred, in F` (both in F), `X required; Y preferred in F`
  (only Y); `PhD or equivalent research experience in F`; `degree with ...
  knowledge`; `preferably with X background`; `with X direction`; `or 8+ years
  of directly related experience`, `or a suitable combination of education,
  experience and training` are the second route. *The explorer's kinds*
  (confirmed by the process): activities before one object stay one
  (`design, deployment and support of network solutions`); `knowledge about`,
  `Qualifications/experience/knowledge of`, `X-Knowledge`, years written out
  (`five years`, `Seven (7) years`) and `progressively responsible`; a
  language written as `I hear English is very fluent`. *Translation*: Danish,
  Finnish and Czech are recognised by their words and go to opus-mt-da-en,
  -fi-en, -cs-en (Danish had gone through the Swedish model); a few French
  words the lists missed (`Confirmé`, `Rigueur`); `Maîtrise Pack office` is
  command of Microsoft Office and `maîtrise d'œuvre` is construction project
  management, not degrees. *Acronyms*: `canon` keeps the S of `IDMS`, `HRIS`.
  Measured on split and decomposition alone: batch 2's degree flags 56 -> 10,
  optional tails 2 -> 0, 2.3% of items changed; batch 1 69 -> 7, 3.7%; every
  change read, two that went worse fixed before release. Left, written in the
  catalogue as open: broken fragments and long lists (no reliable detector,
  watched by the explorer).
- **0.4.4** · 2026-11-17 · every error the agents found in batch 3, and the
  user's first human review (batch 2, 100 items: 25 wrong, CI 17.6–34.3%; the
  inspector had caught none of the 25). Batch 3 is now development; batch 4
  measures. *Conventions the user settled after the review*: a named
  technology wins and the words around it go to `extra` (`Cloud engineering
  experience on Azure` -> Azure, `SAP as a technical consultant` -> SAP),
  except a common noun that completes the name into a term (`IR drop
  analysis`, `AI use`), a category name after its modifier (`conversational
  AI`), a licence class, `Interest in`; NAMED examples are the requirements and
  the category goes (`ERP systems such as SAP or Oracle` = 2, `databases
  (SQL/NoSQL)`, `(AWS or Azure)`, `(Ruby on Rails / React)`); common-noun
  examples and what `including` adds stay with the category (`digital
  components such as Ethernet switch, memories` = 1). *Splitting*: a list cut
  before its comma (`, and cybersecurity frameworks`); `X with the ability to
  Y` = 2; trait lists with `eager to learn`; `3 years or more`, `C1 level or
  above`; `is given priority, and ... is better` = 2; one ask once per item
  (`Systems thinking` x3; contexts of one key that name nothing, `communication
  skills with clients, teams`). *Normalisation*: `technical`, `work`,
  `coding` before a frame noun say what kind (`Deep technical mastery of X` ->
  X); `Be/I'm familiar with`; `the field of`, `at least one of`, `from`, `with`
  opening the core; `Ample`, `Vast`, `Highly`, `Multi-annual`; `foundations
  in`; `build and manage a sales pipeline` -> sales pipeline; `Soft skills`.
  *Degrees* (batch 3): HBO/higher professional education, `WO programme`,
  `Bac+5 ... or university master's`, `or the like`, qualifiers before the
  field. *Translation*: Spanish, Dutch, Croatian markers; Chinese `优先`/`更好`
  read as optional. *The inspector learns the review's error shapes*:
  `lead_punctuation`, `comma_in_key` (names only: verb and adjective runs are
  one ask by convention, and flagging them made 3 flags in 4 wrong),
  `edge_preposition`, `duplicate_key` (two parts of one item with one key: a
  name lost). *The explorer*: JSON mode and a retry — on batch 3 its kinds came
  back empty. Measured on split and decomposition alone: inspector flags on
  batch 3 ~630 -> ~130 (with the new detectors applied to both), batch 2 ~700
  -> ~140; on the 100 reviewed items, 20 of 25 wrong ones change and 19 of 75
  right ones change, every one read — all follow the user's notes. Old
  convention tests changed with a comment where the user's call reversed them.
- **0.4.5** · 2026-11-18 · the user's review of batch 3 (100 items, 41 wrong).
  That review read rules 0.4.3: 0.4.4 had already changed 18 of the 41, and
  23 were left — mostly conventions already decided. *The frame goes, the
  thing stays* (each part moved to `extra`): `programming with/in X`, `using /
  leveraging X as ...`, `with a strong focus on X`, `Interest in X` (and its
  `through ...`; this reverses the 0.3.0 control `Interest in AI`), `Exhibit`,
  `concepts of`, `X-based`, `write ...` -> writing; praising adjectives in
  front (`popular`, `modern`, `scalable, highly available`, `other`); `work`
  alone -> work experience. *Names*: `Infrastructure as Code with Bicep (or
  Terraform)` = Bicep, Terraform; a platform named before its services wins
  (`pipelines in AWS with services like S3, Athena` -> AWS); `virtualization
  and containerization (VMware, Docker)` -> the names; a category name keeps
  the noun after it (`AI coding tools`, `API development`); an acronym in
  brackets only abbreviates (`Master Data Management (MDM)`). *One soft skill,
  one word*: `work independently and collaboratively` -> autonomy,
  collaboration; `work as a team` -> teamwork; `Ability to solve problems and
  autonomy` = 2; `Teamwork & Communication` = 2; communication skills `towards
  engineering, product` and skills `to support scripting` are one, the rest
  context. *Degrees*: `Registered studies in` (student), `Successful completion
  of studies in`, the Chinese `Graduate and above, X, Y`; `another relevant
  discipline`, `comparable course of study`, `related professions` dropped.
  `leading CoE / practice / teams`: spaced slashes make a list. *The inspector*
  gets `frame_left`: on batch 3 as run (0.4.3) it flags 274, under 0.4.5 11.
  Measured on the 100 reviewed items of batch 3: 38 of the 41 wrong change,
  7 of the 59 right change (read: an acronym and two names now won, as
  decided); on batch 2's review, 20 of 25 wrong change and 20 of 75 right
  ones, the same as 0.4.4 plus `ITIL Foundations` kept whole.
- **0.4.6** · 2026-11-18 · the user's review of batch 4, the first review of a
  run made with the rules in production (0.4.5): 37 of 100 wrong, and the
  inspector had flagged 2 of them. *Every kind became a detector first*
  (`errors.review_flag`, `errors.item_flags`): `language_as_skill`,
  `context_left`, `name_not_taken`, `bare_verb`, `names_in_extra`,
  `verb_run_left`, `shared_tail_lost`, `head_glued`; `frame_left` and
  `comma_in_key` widened. Measured by `New project/score_review_detectors.py`
  against the person's labels: on batch 4 they find 29 of the 37 (was 2),
  almost all at precision 1.00 — tuned on that review, so also read on the
  reviews of batches 2 and 3, where they find 9 of 25 and 17 of 41 (those
  labels predate the conventions of 2026-11-17, and some detectors read 0
  there: shown, not hidden). *Rules*: a language with how much
  (`Minimum English level C1`, `excellent English understanding`, `sufficient
  mastery of Dutch to understand ...`) is the language, CEFR read first; where
  and what for go to `extra` (`in a fast paced environment`, `within ...`, `to
  interact with`, `with large projects`); a word that adds nothing after a name
  goes (`SQL Domain`, `Data Analytics Methodologies`, `Python software
  development`, `SonarQube for CI/CD`); a vague holder gives way to the name
  it holds (`IT affinity (SQL knowledge)`); named brackets after a gerund are
  the names (`orchestrating hybrid-cloud infrastructures (AWS, Azure,
  VMware)`); coordinated gerunds before one object go (`training and
  evaluating ML models`); `including` over a list that is not all names is one
  requirement (`AI literacy, including ...`); `Spirit of analysis`, `Easy
  contact with colleagues`, `desire to learn`; `a minimum of 3 years in X` is a
  second requirement. *Degrees*: the translator's `Master ' s degree` (13 items
  in batch 4 not read as degrees), fields joined by `/` are alternatives,
  `three-year degree`, `Any degree and 8+ years` = 2. *Columns*: the item's
  years reach every part they apply to (`inherit_years`, not degrees or
  languages); the CSV gets `years_raw`, `level_words`, `qualifier`, `modes`.
  Measured on the reviewed items: batch 4, 23 of 37 wrong change, 2 of 63 right
  change (read: `Agile methodologies` -> Agile, a broken split unchanged in
  substance); batch 3 and 2 as with 0.4.5. Left open in the catalogue:
  `shared_tail_lost`, `bare_verb` (detected, not yet fixed by a rule).
  *Roles in alternative* (the user's call, 2026-11-18, replacing the
  2026-10-30 "always one"): the same role written several ways is one
  requirement, that role (`as an Azure Cloud Architect, Lead Architect or
  Design Architect` -> Cloud Architect; seniority, platform and the other
  wordings to `extra`); different roles are separate requirements (`as a Data
  Engineer or Data Scientist` = 2). Same role = same job noun, the title list's
  (`normalise_title._ROLE_NOUNS`), Developer = Engineer. Over the export's
  91,834 translated items: 46 collapse to one role, 83 split. The
  inspector reads what is left (`roles_in_key`): on the batch 4 run (rules
  0.4.5) it flags 9 requirements of 15,622, all nine roles in alternative.
- **0.4.7** · 2026-11-23 · the agents' findings on batch 5 (rules 0.4.6, red
  6.7%), every flagged row read: 140 degrees and 520 others (472 real, 48 false
  alarms). Written while the user reviewed the same batch, so the review still
  measures 0.4.6 and the detectors. *Two new detectors* for kinds we found by
  hand: `object_in_extra` (the key left empty, what is asked in `extra`:
  `High proficiency in Python`) and `names_dropped` (names before a category:
  `HTML5, CSS3, JavaScript, and frameworks like Angular` gave Angular only).
  *Detector fixes*: `context_left` no longer fires on idioms (`eye for detail`,
  `bias for action`: its `Name for X` branch was case-blind); `degree_not_read`
  no longer on `Scrum Master`, `Agile Master`, `master data`, `a high degree
  of`. *Splitting*: clauses each with their own frame are split first (`3+ years
  of experience in Python, SQL and Spark, strong knowledge of Docker and
  Kubernetes, and experience with cloud platforms (AWS, GCP, Azure)` = 8, and a
  clause with its own frame does not inherit the years of another); names before
  a category are kept; `Header: a, b, c` under a header that is no name drops
  the header when names are among the items, keeps it with the items in
  `extra` when they are all common nouns; `one or more areas:` lists the
  requirements. *Degrees*: a school-leaving diploma is its own level, `school`,
  named `High school diploma`; being enrolled, holding, possessing (`Currently
  enrolled in a`, `Hold a`, `Be a graduate of a`, `Possession of a`) are words
  in front of a degree; `Masters’`, `post graduate`, `Engineer degree`, `STEM
  degree` (field first), `Bac +5 en`, `Hbo`, `Relevant diploma Information
  Technology`, `6+ years of experience with a Bachelor's degree in X`, what
  school it is from and `or equivalent experience` say nothing of the degree.
  *Words*: level words `high`, `perfect`, `intermediate`, `full`,
  `foundational`, `confirmed`, `expert-level` (no longer the core, or an empty
  key); a term that opens on one stays whole (`real estate`, `high
  availability`); kinds of experience (`implementation`, `production`,
  `academic`) give way to the object; attitudes (`appreciation for`, `love for`,
  `eye for` + a field) give way to what they are for; `within <name>` gives the
  name; languages with `CEFR`, `European`, `corresponding to`. *Years*: `3.5+`,
  `5/7`, `two to three`, `from 4 to 7`. Measured on batch 5 processed again
  with its own English: inspector flags 668 -> 460, 4.32% -> 2.98% of
  requirements (with today's detectors on both sides); 3.6% of items change, a
  random 45 read: 5 regressions found and fixed before this line. Left open, a
  long tail: complex sentences still in one key (`comma_in_key` 100), a first
  name copied over a list of others, context lists that over-split one ask.
  *Then the user's review of batch 5* (same day, 100 items, 23 wrong; batch 4
  was 37): the detectors of 0.4.6 found 2 of the 23. Four new detectors from
  its kinds (`errors.review5_flag`: `level_as_core`, `years_left`,
  `availability_lost`, `role_cut`; `with a focus on` under `context_left`):
  8 of 23 on the same review, in sample. Rules, following the notes: an
  attitude stays whole (`Passion for development`, `Desire to`: the user's
  call, so the draft rule that stripped `appreciation for` was removed and
  `desire` left the `frame_left` detector); `with a focus on X` goes to
  `extra` unless X is a name; `Motivated by X` is Motivated; `work
  independently and effectively` is autonomy, `ability to negotiate`
  negotiation; `Senior, Staff or Lead Software Engineer` is Software
  Engineer; `Proven record of shipping and iterating on impactful products` is
  shipping products; `responsible AI engineering` is AI engineering (not
  `Responsible AI`); `recent` is no core; `1 year minimum`; `is preferable`
  marks optional; `Willingness to travel to the United States` keeps the
  travel; experience of a sector or industry is `X sector experience`; the
  Portuguese `Domínio em` is mastery; `You think logically and analytically`;
  `problem-solving` takes no shared `thinking`; the French `préparation d'un
  Bac+4 ou Bac+5 ... spécialisation en Marketing` is Master in Marketing (Bac
  scale as before: +3 bachelor, +4/+5 master). On the review: 18 of the 23
  wrong items now come out as the notes say, 0 of the 77 right ones change.
  Not done: `complex, multinational organisations`, `AI evaluation methods`,
  `Proactive in ...`, and the bracket of common nouns (`editorial skills
  (procedures, reporting, documentation)`), which the note reads as three
  requirements against the convention of 2026-11-17: a question for the user.
  (Answered the same day: the bracket stays the category, `good` the level.)
- **0.4.8** · 2026-11-23 · batch 6 (rules 0.4.7, yellow 5.8%): the agents'
  478 flags read one by one (415 real, precision 0.87) and the user's review
  (20 wrong of 100; batch 5 was 23). *Three conventions changed by the user's
  call on the review's notes*: coordinated verbs over a generic object are one
  requirement per verb and keep the verb (`designing and implementing complex
  solutions` = 2; reverses 2026-10-29 and the batch 4 reading; with a name the
  name still wins, `building and maintaining CI/CD pipelines` = CI/CD); a list
  of areas after the object are requirements (`interpersonal skills and ease
  working with Business, IT, Security` = interpersonal, Business, IT,
  Security); an attitude goes when what follows stands alone (`keen eye for
  spotting patterns`), and stays when it is one generic word (`Passion for
  development`). *Rules*: unknown words in front no longer become the key and
  then delete their siblings in `keep_once` (`Meaningful`, `Operating
  Knowledge`, `Discrete`, `Production-level`, `Native-level`; a vendor in
  front, `Strong Microsoft knowledge in .NET, Visual Studio`); degrees (`WO
  Master's`, the backtick apostrophe, `Associate or Bachelor's`,
  `Degree/Master`, `completed or currently in the final semester`,
  `Education:`, `Studies in X, Y`); `Title: a, b` headers that are generic words;
  `at least` / `minimum of` never a head; `especially`, `for example`,
  `particularly` as introducers; years `Max.`, `approx.`, `experience of 5 years
  in`, `typically N+ years` dropped; the Dutch `is een pré` read as `is a plus`;
  `written and verbal communication` is communication; `technical and
  transverse leadership` is leadership; `how X influences Y` is X; `X projects
  using BI tools` is BI tools; `Sufficient technical depth in`; `make
  independent decisions` is autonomy. *Learning* (the user's question): `Deep
  Learning`, `Machine Learning`, `Deep Reinforcement Learning` stay whole (`deep`
  was read as a level, `Machine` as a generic first word), the translator's
  `in-depth learning` is deep learning, and the soft skill is `learning
  ability`. *Detectors*: `modes_left`, `attitude_left`, `verb_run_left` widened
  to base verbs; `context_left` no longer fires on attitudes, `names_in_extra`
  only when most of the bracket is names, `edge_preposition` knows `across`,
  `bare_verb` no longer fires on `design`/`support`. On the review: the
  detectors find 7 of 20 (were 3, in sample); 15 of the 20 come out as the notes
  say; of the 80 right, 2 change, both by the new verb convention. Batch 6
  processed again: inspector flags 430 -> 345 (2.8% -> 2.2%). 3,000 random items
  of batches 1-6: 6% change, all read; the regressions found were fixed.
- **0.4.9** · 2026-11-23 · batch 7 (rules 0.4.8, red 6.6%: inspector 3.1%,
  judge topic 8 of 30 pairs): the agents' 482 flags read one by one (443 real)
  and the user's review (22 wrong of 100; the inspector had flagged 1 of them).
  *How the notes are read* (the user, same day): a `/` separates the
  requirements wanted, and what is not the requirement (level, years, setting)
  stays in its own column. *Review*: `You study X, Y` is a student in each
  field; `work independently and within a team` is autonomy and teamwork;
  `written communication` is communication (and `communication skills` after
  the modes, 32 keys of batch 7); `SAP interfaces and integrations` is SAP; a
  setting or the people worked with keeps its frame (`experience in
  multinational company environment`, `experience with in-house teams and
  external agencies`); `in collaboration with ...` and `large scope` go to
  extra; `analytical and problem solving capabilities` is two, the level
  shared; `Technical degree` is a degree in a technical field; `Bac +5` written
  `Bachelor's degree +5` is a master, one per field; `Technological know-how`
  and `scientific domain` stay whole; `3–6 years as a A, B or C role` is one
  requirement per role; `Self-motivated with a passion for X and Y` is the trait
  and the passion, the passion's object kept whole. *Agents*: the `@@0##`
  placeholder leak (unmasking ran once); a Title-Case word in front of a frame
  (`Active`, `Core`, `Mid-level`, the translator's `Invented`) is no longer the
  key, but `Strong`/`Thorough knowledge and experience in X` stay one; a named
  skill closes a clause (`Strong Python skills and hands-on experience with`);
  years in months, `N years+`, `two-year`, `4-year`, `years across`; `applying`,
  `using`, `leveraging` are light verbs; a word in front that emptied the key
  (`A clear understanding of`, `Successful track record in`); `Interest or
  experience with X` loses the interest; degrees with `full`, `official`,
  `professional`, `Master-of-Science`, `Master's-level studies`, students in
  their last year written every way, `a indirizzo` read as the field;
  `Bilingual in A and B`; `Upper-Intermediate+`; `relational and
  non-relational databases`; two names over one kind (`RDBMS and NoSQL
  datastores`); the names and items before `such as` a category are kept
  (`Python and ML frameworks such as PyTorch`); more base verbs for the verb
  convention. *Detectors* (`errors.py`): 43 false alarms removed
  (`shared_tail_lost` on soft words, `context_left` on availability,
  `names_dropped` when a category is replaced by its examples, `drive`, `MAX`,
  `360-degree`); new `communication_skills`, `student_not_read`,
  `interest_crossed`. *Measured*: 16 of the 22 notes come out as written, 3
  close, 3 open (two translator failures, one verb-and-artefact phrase); 0 of
  the 78 right items change. Batch 7 processed again: inspector flags 501 ->
  336 (3.2% -> 2.2%, same detectors both sides). 3,000 random items of batches
  1-7: 77 change (2.6%), all read.
- **0.4.10** · 2026-11-24 · batch 8 (rules 0.4.9, yellow 3.9%): the agents'
  364 flags read one by one (326 real, precision 0.90; unflagged rows about
  10% clearly wrong, batch 7 about 20%) and the user's review (14 wrong of 100;
  batch 7: 22; the inspector had flagged 1). *Review*: `SQL with experience in
  BigQuery and MariaDB` is three; `C++/Python`, `Databricks/Spark` are two (a
  slash between two names of a closed list of languages and tools; `CI/CD`,
  `PL/SQL` stay); `engineering practices including Git, CI/CD, ...` lists the
  requirements when names are among them; `data structuring for ...` keeps
  what it is for aside; `Master's program at an engineering school` is a master
  in engineering; `the primary interface with ... customers` is interface with
  clients; `how component-based sites are built` is component-based sites;
  adaptability and problem solving join the soft-skill groups; `appreciation of
  collaboration` is teamwork; `LLM-powered or agentic applications` shares the
  kind; `Certification for TOGAF` is TOGAF; `business analysis and
  communication skills` is two. *Agents*: `Doctor's degree` is a PhD;
  `enrolled (full time) in a Masters program`; `, with a solid experience of X`
  is a second requirement; verbs before a list of objects split on each atom;
  a named header over common nouns keeps them aside (`JVM internals: memory
  model, ...`); `academic track record`; `to support ...` aside; a key never
  opens on `across`/`within`/`with`; `Detail-oriented with a structured
  approach` is two traits; the translator's `is a pre-requisite` from Dutch
  `pré` is a plus. *Detectors*: `soft_skill_ungrouped`, `names_slashed`,
  `named_tail_left`, `certification_key`. *Measured*: the 14 notes come out as
  written (`experience in industry` as `industry experience`, the form of batch
  5); of the 86 right, 5 change, only by the soft-skill group names. Batch 8
  processed again: inspector 741 -> 321 flags with the new detectors (4.7% ->
  2.0%), 361 -> 317 on the detectors of 0.4.9. 3,000 random items of batches
  1-8: 162 change, all read. Earlier the same round (2026-11-23): `a passion for
  X and Y` is two passions, one per object (the user, reversing the one-ask
  reading 0.4.9 gave note [47]). The check's judge now reads 100 topic pairs
  per run, was 30 (`check.SAMPLE`, deployed on 0.4.9 the same day).
  2026-11-24, the user: one group per soft skill (`normalise_req.soft_group`,
  on the `canon` form). Working independently, independent working methods,
  autonomous are `autonomy`; collaboration, collaborative mindset, team spirit,
  team player, working in a team are `teamwork`; analytical, analytical
  thinking, mindset, spirit, working methods are `analytical skills`. Leading
  or managing a team, `Microsoft Teams`, `analytics` and `analytical
  problem-solving` stay as they are. `analytical and problem-solving` with no
  frame is two skills too. Measured on the keys of batches 1-8: 1,023 rows join
  analytical skills, 601 teamwork, 133 autonomy.
- **0.4.11** · 2026-11-26 · batch 9 (rules 0.4.10, yellow 5.5%, the first with
  100 topic pairs: 15% rejected, as on our own data) and the user's review (20
  wrong of 100; the inspector flagged 4). *Merges* the user approved from the
  explorer's near-duplicates (`_MERGES`, on the `canon` form, applied in
  `soft_group` and to past runs in the explorer): the same thing written
  another way takes the name that says it best (`Cyber Security`, `ISO27001`,
  `Unix/Linux`, `IA`, `Datacenter`, `Spring`, `Testing`, `Analytics`, …); a soft
  skill keeps its first spelling (`Take initiative` is Initiative, `Eye` is Eye
  for detail, communication across non-technical stakeholders is communication,
  who with aside); a role is read as its field (`Data Engineer` is Data
  engineering); a degree's field keeps its full name (`AI`, `IT`, `ICT`,
  `Electronics`). Two topics shown under one name in the explorer are one.
  *Review*: `AVEVA solution configuration and integration` is AVEVA; `scripting
  or programming language (Python preferred) for network automation tasks` is
  four; `Subject matter expertise`; `Degree or strong background in X, Y` is a
  degree in each; `cross-functional and international project environments`
  shares the tail and keeps the frame; `backed by ...`, `that ...`, `in
  collaboration` aside; a permit or citizenship keeps its words beside the
  country; `Windows/Mac/Linux` is three; `present X to Boards and executive
  management` is present X; `specialization in` a field is a degree in it; one
  named example in brackets is a requirement beside its category; `X mindset
  with experience ...` is the mindset; `professional attitude`; `Highest level
  of` keeps the level; `passed test of <name>` is the name; `ensuring
  compliance with` is compliance; `Accurate and reliable work` two traits.
  *Agents*: two items sharing a tail after a preposition or a gerund; a name in
  front over a list of names (`SQL skills on DB2 and SQL Server`); `A & B`
  between names with spaces; a slash chain and the slash inside a bracket's
  examples, with more names (Git, GitHub, .NET, Agile, Scrum, Windows, Mac,
  Linux, …); names win inside an activity phrase over a category name;
  `, with practical experience building ...`; multi-word Title-Case names after
  `including`. *Measured*: 17 of the 20 notes come out as written, 3 not
  (`Engineering degree` stays a degree type by the convention of 0.4.7, one
  alternative of a translated Chinese item, one where the note matched the
  output); of the 80 right, 6 change, all by the approved merges. Batch 9
  processed again: inspector 500 -> 328 flags (3.3% -> 2.1%). 3,000 random
  items of batches 1-9: 191 change, all read; the regressions found were fixed.
- **0.4.12** · 2026-11-26 · batch 10 (rules 0.4.11, yellow 3.5%) and the user's
  review (26 wrong of 100; the inspector flagged 5). *Review*: a run of praise
  (`stable, scalable`, `horizontally scalable, mission-critical`) is one run and
  goes aside, also after a verb of making; `write ... code` is programming; `work
  independently and take ownership` is two; `think high-level about X and build
  Y` is two clauses; `SQL for databases such as PostgreSQL` keeps SQL; `X
  management on Y tools` is two; `Exemplary`; the Dutch `Teamspeler` is
  teamwork; the activity before `using ... such as` is a requirement beside the
  names; a concept in Title Case (`Object-Oriented Programming`) yields to the
  names after it; `skills to investigate, reproduce, resolve` keeps what for
  aside; `Independent and analytical approach` is autonomy and analytical skills;
  channels after `across` are where; `ideally X or Y` keeps `ideally` on each;
  `ECC` is not the Italian `ecc.`; `English level with ...` is English;
  languages in a bracket are requirements; `Seven or more years`; `similar
  positions` is prior experience; `eye for detail` is Detail oriented; `various`
  and a closing `concepts` go aside. *Review page*: the head, level, years and
  extra show beside each key. *Explorer*: Europe only, in the counts and on the
  page (the user): a European country, or no country from the European export.
  *Measured*: 22 of the 26 notes come out as written, one was already right in
  its columns, 3 not (a long translated Chinese item, the Dutch `hbo- of
  wo-opleiding` translated as vocational training, one too structured to rule);
  of the 74 right, 1 changes (an empty key written as ''). Batch 10 processed
  again: inspector 2.2% -> 2.1%. 3,000 random items of batches 1-10: 59 change,
  all read; the regressions found were fixed.
- **0.4.13** · 2026-11-29 · general rules instead of one per review row (the
  user, after the retest of batches 6-10 showed a floor at ~5% and 68 of the
  82 wrong rows of reviews 7-10 already fixed one by one). *Soft skills*: a
  trait is its word under any praise in front and any kind-word behind
  (`Exemplary ... skills`, `ownership mindset`, `Proactive attitude`,
  `communicative`, `effective communicator`), matched whole, so
  `inter-process communication` and `ownership of tasks` stay
  (`normalise_req.trait_group`); soft skills joined in one atom are one
  requirement each when every part is one (`analytical and problem-solving
  mindset`, `Reliable and independent working methods`; `atomise._trait_list`).
  *Degrees*: a degree written as a level is the degree (`HBO/WO working and
  thinking level`, `MSc level education`, `werk- en denkniveau`), and
  `, preferably X` or `towards X` after it is its field. *Measured out of
  sample*: batch 11 (never used for rules), 4,000 items: 42 change; 3,000
  items of batches 1-10: 33; all read, one regression found and fixed
  (`a completed IT training`). Sizes on batch 11 before the change: soft
  skills ungrouped ~1% of requirements, degrees ~0.2%, names lost ~0.5% of
  items; keys of 5+ words ~10% (the object buried in its frame: not a rule's
  job, kept for the open-weight model test).
- **0.4.14** · 2026-11-29 · the user's review of batch 11 (rules 0.4.12):
  **17 of 100 wrong**, down from 20-26 on batches 7-10; 0.4.13 had touched
  none of the 17. One rule per kind, each with a control. *Lists*: common
  nouns after `with`, behind an object of its own, say how and stay one
  (`delivering solutions with high availability, resilience, security and
  performance requirements`; `analysis of big data sets with quantitative,
  qualitative or mixed methodologies`), names after `with` are the asks with
  the object aside (`building APIs with Flask, Django` is Flask, Django);
  `functional and regression testing` shares its tail as `hardware and
  software problems` does (testing, development, design, analysis,
  engineering added, and the tail must close the phrase); an item opening
  with its own verb takes no neighbour's head (`respond to user queries, and
  deliver dedicated studies`; `analyzing X and building Y`); hyphenated
  modifiers in a row describe one noun (`high-ambiguity, high-velocity
  environments`), not before `skills`; `..., with the ability to X, Y and Z`
  is the skills and then one per ability; `school and/or work experience` is
  experience, `text and/or numerical data` is data; `in one of these fields`
  says nothing and `through an internship, student job, or first job` is
  one way in (work experience). *Frames*: `high level of X` is X with its
  level; `Academic background in X, Y` is a degree in each; `Motivation to
  <develop something specific>` is the development, `Motivation to learn`
  stays (and joins Willingness to learn); `from legacy code` is context;
  `German or another European language` is German. *Groups*: dashboards
  built or designed are Data visualization (the user's note; `Power BI
  dashboards` stays Power BI); `data driven` is a trait, so `analytical and
  data driven mindset` is two; `Azure Databricks reporting` is Azure
  Databricks. *Translation*: `Dimixing` (Italian `dimestichezza`) is
  familiarity; Dutch items read as English by `in`/`of` get Dutch function
  words; Polish has its own model, opus-mt-pl-en, measured 11 of 12 right
  against 6 of 12 for the multilingual one (`Nastawienie na klienta` was
  `Nastawienie in Klienta`, `Niezawodność` was `Insolvency`). No rule for
  [40] `RF antenna signal propagation behavior, best practice design and
  assessments`: the object spread over the sentence is the open-weight
  model's case. *Measured*: 4,000 items of batch 11, 79 change; 3,000 of
  batches 1-10, 61; every line read, six regressions found by the diff and
  the tests and fixed before release (`Multinational Company environment`
  read as a name, `communicate clearly with customers` kept whole, `Test
  strategy` read as a verb, `good development practices` sharing a tail,
  `problem-solving, and critical-thinking skills` merged, traits after
  `with` kept whole). 775 tests, 138/138 pattern cases.
- **0.4.15** · 2026-11-30 · the user's review of batch 12 (rules 0.4.14):
  **6 of 100 wrong**, from 17 on batch 11. One rule per kind. *Traits*:
  `solution-oriented and determined approach` is two (`approach`, `way of
  working` join the kind-words; Solution oriented, Determination, Goal
  oriented, Results oriented are groups); `team spirit` is teamwork also
  under praise (the kind-word `spirit` was peeled first and left `team`),
  and `team spirit and ease in working with IT and trade partners` is
  teamwork plus the areas, as batch 6 decided. *Frames*: praise in a row is
  one run (`Strong, proven`; two words of intensity keep the first, a word of
  kind stays: `Strong hands-on`), which lets the verb rule see `frontend
  expertise in architecting and building ...`; a field in front of the frame
  that the object says again goes; `architectural experience with X` is X.
  *Degrees*: `Current studies at a university/... in X, Y` is a student in X
  and in Y (after a school the field opens with `in` only: `the University of
  Applied Sciences Upper Austria` is a name). *Languages*: what the language
  is for goes (`English business written and spoken to exchange with
  suppliers` is English). *Names*: kinds of one practice in a named tool are
  the tool, the kinds aside (`incident, problem, change, request, and
  knowledge management using ServiceNow` is ServiceNow, the user's note).
  *Measured*: 4,000 items of batch 11, 18 change; 3,000 of batches 1-10, 9;
  every line read, two regressions found and fixed before release (`Solid,
  proven experience ..., AWS experience is preferred` lost a requirement;
  `the University of Applied Sciences` read as a field). 789 tests.
- **0.4.16** · 2026-12-01 · the user's review of batch 13 (rules 0.4.15):
  **17 of 100 wrong**, from 6 on batch 12. One rule per kind. *Traits*: a
  list under one kind-word is one requirement each, now also under `working
  methods` and `thinking ability` (Structured, Technical thinking are groups;
  `analytical thinking` is analytical skills); a quality in front of a trait
  says how (`creative problem-solving` is problem solving); `attention to
  detail` is Detail oriented; a soft skill and where it is applied is the
  skill with its context aside (`attention to detail with incident records`),
  traits after `with` are more traits, `with the ability to ...` is a second
  requirement (not after communication, whose audience stays its context).
  *Slashes*: three names or more in a chain are each a requirement
  (`MySQL/MongoDB/Redis`; not in a bracket, not after `at a`, not categories
  alone); `Spring Boot/Cloud` is Spring Boot and Spring Cloud; three phrases
  of two words or more between slashes are three asks. *Lists*: three
  qualities or more in front of one noun are that noun (`large, heterogeneous
  and distributed ICT infrastructures`); four aspects or more after a named
  product, right after a preposition, are that product with the aspects aside
  (`SharePoint Online architecture, governance, ...`; not a language, not with
  `including`); a generic part after a named one is its setting (`the Windows
  client environment and the common client operating systems`). *Frames*:
  `Well-versed in` is `versed`; `Consistent track record of successful X
  delivered and managing their lifecycle` is X and managing X lifecycle;
  after a colon, a sentence to the reader goes (`AI-first mindset: you use
  ...`). *Names*: `Object-oriented programming` is one term; roles written
  once at the end belong to every item (`as software, ML or AI engineer`),
  ML engineering and AI engineering are fields; curiosity about where the job
  is going is Career ambition, an AI-first or AI-native mindset is AI tools;
  `address`, `tackle`, `prevent` ... are verbs. Extra no longer keeps the
  brackets of a context. Not handled: `a master's degree in the above`, whose
  field is in another item. *Measured*: 4,000 items of batch 13, 88 change;
  3,000 of batches 1-12, 64; every line read; regressions found and fixed
  before release: a sentence-opening capital and a language read as product
  names (`Knowledge of cloud, identity, ...` had become one requirement),
  praise words that are levels removed before `track record`, slash chains
  inside brackets (`Linux administration (RHEL/CentOS/Ubuntu)` counted Linux
  three times), the batch 10 decision on `structured approach to work` kept.
  825 tests.
- **0.4.17** · 2026-12-02 · our own reading of batch 14 (rules 0.4.16; the
  user's review of it is still to come), plus two calls of the user the same
  day. Found by the inspector, the explorer and two random readings of 45
  items; one rule per kind, each with a control. *Degrees*: `with a strong
  focus on X` is `in X`; `or equivalent relevant experience in X` and `or
  foreign equivalent degree` say nothing of a field; `an advanced degree
  without experience` is a degree; a dash before the fields says `in`
  (`Undergraduate degree — Computer Science, Cyber Security`); `(preferred)`
  between two alternatives is not part of the field; `such as an M.Sc. in X, Y`
  names the degree; `B.E` and `M.E` need no last dot; `Bachelor's training
  +5` is Bac+5 and so is `Advanced Computer Science Training Bac+5`; `Enrolled
  in a Bachelor's or Master's degree in X` is a student of X, once (the lead
  stays on every atom); `Degree in X or Degree in X or Y` is two (the
  translator wrote one degree twice); two whole degrees joined by `or` are two
  asks. *The user's calls*: the Italian `Diploma` is the school-leaving
  certificate, stays `Diploma` and is a requirement different from `Degree`
  (`repair_translation` writes `Italian Diploma` only where the Italian says
  `diploma` and the translator `degree`, and only where it opens its phrase;
  the French `Diplôme`, the Finnish `Diplomi-insinööri` and the Dutch `Diploma`
  stay degrees); `relational SQL` and `Relational database` stay whole and are
  not the soft skill `relational skills`. *Language*: a CEFR level split off
  its language (`English B2, C1 is a plus`, `min. B2`, a bracket of two levels)
  joins it; 30 more languages (`Bengali`, `Hindi`...); `the English` loses its
  article; `Easy to communicate in English` is English. *Names*: the dot of
  `.NET` stays when a name is cut out of a phrase; `Data Domain` is a product;
  `R&D` is a department; two chains of names with slashes (`Java/Kotlin and
  Spring Boot or Node.js/TypeScript`) are no longer crossed (four asks none of
  them written) and what the rules cannot separate goes to the language
  model; `Azure cloud projects` is Azure. *Not asks*: `or other languages`,
  `or similar planning and tracking tools`, `or in similar roles` after a role
  are taken off (not before a preposition, and the kind word must close the
  phrase); `one or more databases` is a number (not before a name, not
  `fields of`, not years); what a thing is for (`to ensure ...`, `to enhance
  ...`, `from vision to results`) goes to `extra` (not from a trait, not from
  a compound); `requiring height of view` loses `requiring`; `Interests for X`
  is an interest; `Knowledge and experience on X` is one ask; `reperibilità`
  is on-call duty, not `retrievability`. *Measured*: 3,000 items of batch 14,
  33 change; 3,000 of batches 1-13, 24; every line read. Regressions found by
  that reading and fixed before release: the `Diploma` label taking the French
  `Diplôme (Bac+3)`, the Finnish and Dutch ones; `or other cloud technologies`
  cut at `cloud` and leaving `Ceph technologies`; `one or more Azure components
  such as ...` and `one or more fields of ..., including ...` losing their
  list (5 asks became 1, 4 became 1); `Fluent Polish and English (minimum B2
  level)` losing `Fluent` on English; `or similar roles within financial
  services` taken off; the name `Engineering` left after a purpose was cut from
  a compound; `Industrial expert diploma` getting the marker inside its phrase.
  Not handled: `&` between names (`PowerMax & Data Domain`, `ETL & Informatica`)
  until the user gives a rule; `Diploma o Laurea` when the translator kept
  only one of the two words; the marker `is a plus` after a list with a
  removed `or other X` stays on the last item left. One more regression, found
  by the whole suite: `or in a similar role within Identity & Access
  Management` is two asks (the batch 7 decision), so `or in similar roles` is
  taken off only when no field follows. 882 tests.
- **0.4.18** · 2026-12-04 · the user's review of the explorer
  (`New project/REVISIONE_EXPLORE_2026-12-02.md`, parts A and E, the
  recommendations included): about 80 merges, each decided on what the entry
  holds, not on its name (10 proposals of 2026-12-02 were wrong by name and
  were corrected before the decision: `Trustworthiness` held Trust & Safety,
  `Cloud-native development` was the generic `cloud` topic). *Fixed rules,
  for new batches too*: the wordings in `_MERGES` (a new batch writes the
  agreed name: OOP is Object-oriented programming, Initiative and Self-starter
  are Proactive, flexibility is adaptability, Learn quickly is Willingness to
  learn, Product Owner is Product ownership, SharePoint Online is SharePoint,
  Scrum Master is Scrum...); a degree's field in `_FIELD_NAMES` (Business is
  Business Administration, Information Security is Cybersecurity, Informatics
  is Computer Science, scientific is Science; whole fields only, `Business
  Informatics` stays); `practice` and `smooth` around a language; `Explain
  technical concepts to non-technical audiences` is communication, the
  audience aside; the trait `Structured` is Structured working methods (the
  user's call; alone it was dropped from the explorer as generic). Trust
  services, TrustZone and Trust & Safety are `Trust services`, not the trait
  (the user's change to the proposal). *The explorer* (`explore.py`): the
  topics of stored rows join (`OBJ_MERGES`, `_merged`, `edu_field`); a name the
  rules fixed is its own entry whatever topic the frozen dictionary gave it,
  and is not dropped for it (`OWN_ENTRY`: Backend development sat in `frontend
  development`, Embedded systems in `systems` and was dropped as generic,
  Operating systems in `linux systems`, Product ownership in the trait
  `ownership`; and, the user's call on earlier names, Data science in `data
  engineering`, Solution architecture in the trait `solution oriented`, AI
  tools and AI engineering in `ai`); an acronym in brackets made a name the
  dictionary placed `nuovo`, with no topic, so the rules write the known
  spelling and the explorer shows the acronym (`SHOWN_AS`); the category floor
  is 0.4 of the median, was 0.5 (the user's call: the merges took the small
  variants out, every median rose, and 26 real requirements that were shown,
  Scala, NLP, Datadog, would have been hidden); the topic of debris `leergier`
  (shown as `And`) is generic, and a word added to GENERIC now also leaves the
  rows stored before it when the explorer is built. Kept apart, on reading: `Intercultural` (a
  trait), `Self-organized`, `access control` as a word (rules 0.3.0; its topic
  joins), `lead` alone as a trait. *Measured*: `rule_diff` on 4,000 items of
  batches 1-14 against 0.4.17, 229 change: 224 only by the name (each an
  approved merge, or its capital), 5 read one by one and intended (`identity`
  and `access management`, cut apart, are one ask; `Self-starter` and
  `proactive` in one item count once; `analytical and complex problem-solving`
  is two, as `analytical and creative` in 0.4.16; the audience aside;
  Information Security beside Cybersecurity counts once). One regression found
  by that reading and fixed: `lead` alone as a trait took its context (`Leads
  with strong agile project management skills` became Leadership). Every name the rules write sent through
  dictionary 0.4.6 (125 names; 5 do not reach their entry: Career ambition,
  Technical thinking and Network protocols are near-synonyms of the topic they
  sit in, left on purpose; a bullet `Leading engineering teams` or `Trust
  services` alone reads its capital first word as a name, as in 0.4.17); the
  explorer rebuilt on the export's adverts: 738 entries shown before, 699
  after, none that was shown is hidden, 49 new names. A first version of these
  rules reached the wrong entry in 17 of 98 cases of a new batch: the tests on
  the rules alone did not show it, sending the names through the dictionary
  did. 1,113 tests.
- **0.4.19** · 2026-12-04 · part D of the explorer's review (the user's call:
  find the rule, change it, get the right result), and B12. Entries named by
  a word that names nothing, because a rule or the translator lost the
  requirement inside. *The translator's words* (`MT_FIXES`): `Trusted with`
  is the German `Vertraut mit`, familiar with (D31); `Standby for` is
  `Bereitschaft`, willingness (D5); `Self-employment` is `Selbstständigkeit`
  (D6); `Mind.` before a number is `mindestens`, at least (D7); `Relationship
  databases` are relational (D8); `IC/CD` is CI/CD (D9); `Convincing power` is
  persuasiveness (D20); `sens du détail` (D24); and in `repair_translation`
  the Dutch `hbo- of wo-opleiding`, translated `vocational training`, is an HBO
  or WO degree. *Reading*: the address to the reader goes (D1: `You're
  comfortable with Python` is Python, `You have a Bachelor's in X` a degree);
  what one is available for is the ask (D10: travel, on-call duty); two frames
  over one object, alternatives too, are one ask (D12: `Affinity with or
  knowledge of X`); working alone and in a team are two asks (D14); the kind of
  work on a named thing goes aside (D16: `Support for Dynamics 365`); two
  prepositions as alternatives are one (D19: `working in or with X` left
  `in`); the energy sector (D21) and the technical training (D22) are not the
  trait or the skill they shared a topic with; `Graduated in X` and `Tertiary
  degree in X` are degrees (D26), `Graduated from an engineering school` the
  engineering school (D34, as E9); a degree in communications engineering or
  technology is in Telecommunications, for a degree the rules read only (D30:
  the stored topic holds media degrees too); a first word in -ing or -driven,
  or `Trust`, opens a phrase and is no name (D32: `Test-driven development`
  was `Test-driven`); `Comfortable working with data` is the affinity with
  data (D33, A9); `PCs` are personal computers, not the PCS system (D27);
  `powerquery` is Power Query (D20); business analysis is the Business Analyst
  entry (B12, the user's call); `looking` names nothing. Already read right by
  0.4.16-0.4.18, so fixed by reading the export again: D2, D3, D4, D11, D15,
  D17, D18, D23, D25. *Measured*: `rule_diff` on 4,000 items of batches 1-15
  against 0.4.18: 38 change, 15 only by the name, 23 read one by one and
  intended (degrees recovered, frames resolved, `autonomy` and `teamwork`
  split, `Relationship databases` no longer interpersonal). Two regressions
  found by that reading and fixed: `vocational training` taken as Technical
  training (it is its own entry, B14, and the Dutch degree); `within a team
  environment` left `teamwork environment`. One side effect kept: aspects in
  brackets after a product stay with it (`Azure expertise (IAM/RBAC, Policies,
  Tagging, ...)`), the reading of 2026-12-01. Every name the rules write sent
  through dictionary 0.4.7: 128, 3 not reaching their entry (the near-synonyms
  left on purpose). 1,172 tests, and the two gates that read the local data.
- **0.4.20** · 2026-12-06 · the user's review of batches 14-17 (wrong: 17, 25,
  12 and 21 of 100; batch 14 ran on 0.4.16, 15 on 0.4.18, 16-17 on 0.4.19).
  The user's call: turn the errors into rules, retest until they are split
  right, set aside for a language model what no rule reads. 79 items: the 75
  marked wrong and three marked right with a correction in the note. *Read
  from the notes*: after `, with experience X` comes the context of the ask
  before it (`Proficient in .NET 8, with working knowledge of .NET Framework`
  is .NET 8, `Strong proficiency in C, with experience writing firmware` is C;
  one thing only, a list there is split as before); a frame over one word that
  names nothing alone stays in the key (`admin skills`, `documentation
  skills`, `technical understanding`, `understanding of the process`,
  `Understanding of users`), in the order written (`system understanding`), for
  a closed list of qualities and generic nouns, never over a soft skill, a
  name or an activity; teamwork also when written `work collaboratively in a
  team setting`, `thrive in a collaborative environment`, `collaborate with
  Product Managers`; adaptability to X is adaptability, X aside; the head in
  front of a bracket of kinds is repeated (`migrations (mail, endpoints,
  cloud)`, `testing (unit, integration, e2e)`); kinds of shift (`night
  shifts`); `or another regulated domain`, `or other ... industries` say
  nothing; two editions of one product are the product (`Power BI Desktop
  and Power BI Service`); `Java 8 or higher` is Java, the version aside;
  degrees: fields in `relevant field (e.g. X, Y)`, `completion of studies (X,
  Y)`, `Fachinformatiker`, `Graduates of an undergraduate or master's`,
  `Higher education with N years in X`, `or a comparable qualification` names
  nothing, `, or in` is one list of fields, the Italian `three-year or
  master's degree`; the right to work somewhere is `Eligible to work in X`;
  `Conducting large-scale transformations` keeps its verb (the note);
  `energy` after `characterized by` is Energetic, `contact with people`
  Easygoing (the note). *The translator's words*: `professionEnglish`, the
  Dutch `Uitgesproken trackrecord` (`Spoken track record`), the Lithuanian
  `tarpfunkcinius` (`telephonic`, cross-functional), the French `Rigueur et
  sens de l'organisation` half translated, the Turkish `güçlü` (`powerful`) and
  `Having`. *Found while reading*: `Ability to work in a team` was `team` (the
  edge rule cut `work in` before the soft skill was read); `Clean code` was
  `Clean`; `Must have` / `Must be` opening an item was the key of all its
  parts, and parts with one key were dropped (`Must be pursuing a degree in X`
  is now a student in X). *Set aside for the language model* (six, in
  `New project/output/llm_set_aside/`, local): a Chinese list of architecture
  patterns, the Swiss vocational training, a Chinese sentence on learning, a
  verb with two objects into three results, two sentences with a relative
  clause. *The user's answers* (same day, four items with no clear note):
  `Oracle PL/SQL` is two, Oracle and PL/SQL (a role stays one); two verbs
  that say one thing keep one, said again before each object (`interpret
  drawings`, `interpret BOMs`, `interpret procedures`; `BOM` is no name); what
  a structure is for names the ask when it is a name (`deployment
  architectures for production-grade AI` is production-grade AI, and
  `production-grade` before AI is no level); `Passion for New Business` stays
  whole, the attitude kept before a generic object however it is written.
  *Changed readings*: the
  batch 9 test `Proficiency in Python, with practical experience building
  applications using LLMs` is now Python alone; `Excellent relational skills`
  is `relational skills`. *Measured*: the 73 items the rules can read come out
  as the notes and answers say (73 of 73; 2 of 79 were right already before).
  `rule_diff` against 0.4.19 on 4,000 items of batches 14-17 and 3,000 of
  batches 1-13, every changed line read: 58 and 36 change, all intended (the
  review's own items, `technical skills` and the other frames kept, teamwork
  and autonomy read whole, degrees and languages recovered, `or other X`
  filler gone, versions with `or higher`). The first draft changed 95 and 60:
  some twenty regressions found by that reading and fixed before release
  (`, particularly Excel` read as `including`, headings that carried a level
  dropped with it, every word in -al taken for a quality, `IT Operations or
  system administration`, `Concepts and Tools like Selenium`, a version
  already in a bracket, `work effectively` left alone), each now a control
  in `tests/test_rules_0420.py`. 1,325 tests.
  Then (2026-12-13, rules unchanged): **the inspector and the archivist are
  one agent** (`inspector.py`; the user's call of 2026-11-19, made then).
  Each kind of error is written once: the detectors' stage, error and phrase
  moved from `errors.INSPECTOR_DETECTORS` and `errors.CAUSES` into the
  catalogue's `detectors` section, which `errors.py` reads. A detector shared
  by several kinds now reads its verdict from its own entry: until then the
  last entry in the file won, so `shared_tail_lost`, open, read `residual`
  through a later kind. A run's check writes one `inspector` block (counts,
  cases, verdicts, proposals) where it wrote `degree_suspects` and
  `archivist`; the history line carries its public part; older lines are read
  through `inspector.stored`. The per-detector measure against a review moved
  from `New project/score_review_detectors.py` into `inspector.measure`
  (same rows on batch 7's review). 1,342 tests.
  Then (2026-12-13, rules unchanged): **the judge is measured against the
  person's review**. Calibrated once on 74 software pairs (2026-11-05) and
  about two points of every run's colour, it had never been read against a
  review. The check now asks it every decision by similarity inside the
  review's own 100 items (`check.review_pairs`; one question asked once
  across the tasks), kept as counts in `reviews/<job>/judge.json`, and the
  review scores it (`review.measure_judge`: precision; recall on the wrong
  items holding such a decision). Measured on the 16 reviews already made
  (`New project/score_review_judge.py`, the local judge): 0.30 / 0.16 — and
  not a measure of the judge, because the review showed `atom -> key` and
  never where a key was placed (`Temenos` beside `Meraki` looked right). The
  sample now carries `placed` / `placed_with`, the page shows them, and the
  judge is read only on samples that do. 1,345 tests.
  Then (2026-12-14): **the explorer agent is the inspector's lens, and the
  curator agent is removed** (the user's calls of the day).
  *The lens.* From batch 6 on the explorer found no new kind: every find was a
  known kind on an item the detectors had passed, a double check of the
  inspector, so it is now part of it (`inspector.lens`). Prompt x3 reads
  `CONVENTIONS.md` word for word, one new file with the readings decided
  review after review; x2 (2026-11-16) wrote the counting rules into the code
  and fell behind them (on the strategy batches it called `managing project
  budgets` wrong, right since 2026-11-23). The grouping call is gone: each
  item's reading names its kind. It reads only items no detector fired on
  (`item_detectors`, every detector), and also every item of the review's
  sample, kept as ids in `reviews/<job>/lens.json`, so a review measures it
  (`review.measure_lens`: precision, recall, and detectors-or-lens recall).
  Never a light until that is read (bar 0.60, fixed 2026-11-16). Stored under
  `inspector.lens`; runs before read from `explorer` (`inspector.stored`,
  `lens_of`); `/v1/admin/lens` (old `/v1/admin/explorer` kept); switch
  `KARIMI_LENS=vertex` (`KARIMI_EXPLORER` still read).
  *The curator.* 55 lines in its log in a month, 2 turned down by the judge,
  and of the joins standing several wrong (`Communicative English (B2+)` ->
  `B2+`, `.NET development experience (C#, ASP.NET MVC)` losing both names).
  Its joins a person keeps go into `normalise_req.ALIASES` (rules 0.4.21,
  `New project/curator_aliases_review.py`); the dictionary no longer reads
  `curator/aliases.jsonl` and its version loses the `+aN`. ⚠️ Released with
  0.4.21, never before: without it the standing joins fall back to `nuovo`.
- **0.4.21** · 2026-12-14 · the curator agent's joins a person kept become
  rules (`normalise_req.CURATOR_JOINS`), with the agent's removal above. Its 33
  standing joins (the log's copy of 2026-12-10) were read by the user with a
  suggestion each: 27 kept, 2 dropped (`Communicative English (B2+)` -> `B2+`,
  `.NET development experience (C#, ASP.NET MVC)` losing both names), 4 left
  out unconfirmed (`CSV`, `SRE`, `directory` twice). Of the 27, the rules of
  0.4.20 already make 11 (`EDA tools` -> EDA, `CI/CD`, `SAFe`, `M365` ->
  Microsoft 365...); the other 16 are a closed list, what the join takes off (a
  version, `services`, `platforms`, `environment`) going to `extra`: `Java 11+`
  -> Java, extra `11+`. A version not on the list stays (`Java 17`, `ISO
  27001`, `SOC 2`). Measured on every requirement already made (448,043:
  software batches 1-17, the strategy base, strategy batches 1-2): 29 change.
  `tests/test_rules_0421.py`; one expectation of 0.4.10 moves with it (`eCommerce
  environments` -> eCommerce). The joins made after 2026-12-10 (about five, on
  the strategy batches) were not read: they are not in the list.

## Dictionary

- **0.0.dev1** · 2026-11-04 · development freeze of the current batch, NOT for
  release: `must_have_atoms.parquet` was split before P10–P15. Release starts
  at 0.1.0 after regenerating the batch with the current rules.
- **0.0.dev2** · 2026-11-04 · same batch as dev1, now with `reference.json`:
  the bands run reports are read against. Measured on 10% of dev postings
  the dictionary did not see: 59.6% of requirements found as written, 10.8%
  placed in a group by similarity, 11.5% topic only, 18.1% `nuovo`; 38% of
  titles `nuovo`. Lookup agrees with the batch group 76.8% when it places by
  similarity, and with the batch topic 46.3% when it gives a topic only.
- **0.1.0** · 2026-11-04 · first release candidate. Batch regenerated with
  the current rules (P10–P15 included); 98.4% of occurrences keep their group
  against dev2 (`freeze --diff`). Measured: parity with the batch 100% of 767
  items; blind count 78.0% exact (CI 67.8–88.1%); wrong merges 1/14
  requirements, 0/9 roles; all release gates pass (`pytest -m gates`). On
  postings the dictionary did not see: 59.7% known, 10.7% group by
  similarity, 11.5% topic only, 18.1% `nuovo`; titles `nuovo` 36.9% (38.0%
  before variant lookup).
- **0.2.0** · 2026-11-10 · batch regenerated with rules 0.3.0: grouped by
  space and object (`experience` and `competence` together, `education` and
  `language` apart), cores one spelling apart joined. 97,628 cores, 74,033
  groups (was 87,703), 49,120 topics (was 62,822). On postings the dictionary
  did not see: 65.6% known (was 59.7%), 8.8% group by similarity, 11.3% topic
  only, 13.2% `nuovo` (was 18.1%); titles unchanged. Lookup agrees with the
  batch group 72.5% when it places by similarity (was 77.2%): the groups are
  larger, so the nearest core and the batch's most frequent one differ more
  often. Built and read with rules 0.3.0 only: older rules look it up with
  keys it no longer holds. Judge's reference (`check --reference 0.2.0`): it calls
  13 of 150 group decisions wrong, 8.7% (was 7, 4.7%; p ~ 0.25, not
  significant), topics 10% (was 11%). Read: ~5 real errors (`Expresso` ~
  `Express`, `Innate` ~ `Endevor`), the rest narrower/broader. Likely cost of
  the one space: experience, competence and ability are now searched
  together, so more cores sit above 0.90 by chance.
- **0.3.0** · 2026-11-11 · batch regenerated with rules 0.4.0 (one group per
  degree). 98,396 cores, 74,470 groups, 49,543 topics. On postings the
  dictionary did not see: 65.5% known, 8.9% group by similarity, 11.2% topic
  only, 13.2% `nuovo`. Judge's reference: 11 of 150 group decisions called
  wrong (7.3%), topics 9%.
- **0.3.1** · 2026-11-13 · batch regenerated with rules 0.4.1 (degrees read
  right). 97,749 cores, 73,968 groups, 49,161 topics. Parity with the batch
  99.4% of 1,533 items; blind count 78.0% exact (unchanged); release gates
  pass. Lookup on held-out postings agrees with the batch group 99.6% when
  known, 72.5% when placed by similarity. Judge's reference: 8 of 150 group
  decisions called wrong (5.3%, was 7.3%), topics 12% (was 9%; 150 pairs,
  within noise). Explore: Bachelor in Computer Science 873 adverts (was
  747), Master in Computer Science 811 (was 622).
- **0.3.2** · 2026-11-15 · batch regenerated with rules 0.4.2, the 866 items
  in other languages translated first. 96,966 cores, 73,274 groups, 48,821
  topics. Parity with the batch 99.4% of 1,533 items (the same 9 Swedish
  differences as 0.3.1); lookup agrees with the batch group 99.6% when known,
  72.5% when placed by similarity; blind count 79.7% exact on the blind half
  (was 78.0%), 80.9% on all. Judge's reference: 14 of 150 group decisions
  called wrong (9.3%, was 5.3%; p ~ 0.2, not significant), topics 11% (was
  12%). Read: all 14 are narrower/broader or a frame over one object
  (`leading AI adoption` ~ `AI adoption`, `application lifecycle` ~
  `application lifecycle management`), none a different thing; 0.3.1's 8
  held two (`Living` ~ `Vivado`, `database access management` ~ `Access
  database`). Explore: 815 requirements
  (was 813); `HBO work` and `Completed HBO` are Bachelor; Bachelor (any
  field) 365 adverts (was 256), Bachelor in Computer Science 903 (873),
  Master in Computer Science 830 (811); Lithuanian enters. A first 0.3.2 was
  built the same day without the 866 translations, never published, and
  discarded.
- **0.3.3** · 2026-11-17 · batch regenerated with rules 0.4.3, the items now
  read as Danish, Finnish, Czech or French translated first (139 per new
  model). 96,296 cores, 72,744 groups, 48,484 topics. Parity with the batch
  99.4% of 1,533 items; lookup agrees with the batch group 99.6% when known,
  72.4% when placed by similarity; blind count 79.7% exact on the blind half,
  unchanged; pattern cases 138/138. Judge's reference: 12 of 150 group
  decisions called wrong (8.0%), topics 10%. Explore: 816 requirements. The
  whole chain took 57 minutes on a machine with nothing else running.
- **0.3.4** · 2026-11-17 · batch regenerated with rules 0.4.4 (the user's
  review conventions: a name wins, named examples are the requirements). 79,570
  cores (was 96,296: -17%, the same technology no longer split across its
  contexts), 60,207 groups, 40,447 topics. Parity with the batch 99.4% of 1,533
  items (casing and one `and industry` split); lookup agrees with the batch
  group 99.6% when known, 71.9% when placed by similarity; blind count
  unchanged on the blind half, found/human 1.128 -> 1.117. Judge's reference:
  11 of 150 group decisions called wrong (7.3%, was 8.0%), topics 17 of 100
  (was 10: within the noise of 100 pairs, ±7 points, and read — mostly coarse
  topic merges such as `Technical autonomy` / `Operational autonomy`, not the
  new rules). Two rule artefacts seen there, left for 0.4.5: `Interest and
  experience in X` keyed `Interest and`, `experience minimum in X`. Explore:
  806 requirements. Chain 48 minutes.
- **0.3.5** · 2026-11-18 · batch regenerated with rules 0.4.5 (the user's
  review of batch 3). 78,403 cores (was 79,570), 59,572 groups, 40,157 topics.
  Parity with the batch 99.3% of 1,533 items; lookup agrees with the batch
  group 99.6% when known, 72.8% when placed by similarity (was 71.9%). Blind
  count on the blind half unchanged; on all labelled items exact 80.9% ->
  80.0%, under-split 4.3% -> 5.2% (those labels predate the conventions of
  2026-11-17 and 2026-11-18). Judge's reference: 5 of 150 group decisions called wrong
  (3.3%, was 7.3%), topics 9 of 100 (was 17). Explore: 809 requirements.
  Chain 59 minutes.
- **0.3.6** · 2026-11-18 · frozen on a draft of rules 0.4.6, before the
  roles-in-alternative rule. **Never released**: kept only because a
  dictionary is never overwritten. Judge's reference 9 of 150 groups, 13 of
  100 topics.
- **0.3.7** · 2026-11-19 · batch regenerated with rules 0.4.6 (the user's
  review of batch 4, roles in alternative included). 76,438 cores (was
  78,403), 58,064 groups, 39,229 topics. Parity 99.35% of 1,533 items, as
  0.3.5 (the 10 differences are translations). Lookup agrees with the batch
  group 99.6% when known, 72.8% when placed by similarity; blind count
  unchanged (exact 79.7% on the blind half, 80.0% on all). Paired-label
  errors: groups 8 -> 7, topics 3 -> 2. ⚠️ Judge's reference: **11 of 150
  group decisions called wrong (7.3%, was 3.3%)**, topics 11 of 100 (was 9).
  Not significant (Fisher p = 0.20; each reference draws different pairs),
  but the wrong direction, and it makes the reference every run is compared
  to more lenient. Read pair by pair: 2 wrong merges (`Telework` ~
  `telephone`, `logic applications` ~ `programming logic`); most of the rest
  are right groups whose new core still carries a frame the rules do not
  strip (`role in Machine Learning`, `integrating models into production
  systems`, `accompany architecture decisions`, `supporting applications in
  regulated environment`): batch 5's round. Explore: 803 requirements.
