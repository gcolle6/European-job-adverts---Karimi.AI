# Revisione di Explore — 2 dicembre 2026

Fonte: l'indice pubblicato il 01/12 (946 requisiti visibili, 95 nella coda). Il contesto
di ogni voce viene dagli item reali da cui nasce (export + lotti 1-14, 396.721 righe), letti
con `scratchpad/explore_review/ctx.py`. Numeri = annunci in Explore.

Rispondi per numero: **sì / no / altro nome**. Niente viene applicato senza il tuo sì
(convenzione del 26/11: le unioni approvate vanno in `_MERGES`, mai in silenzio).

## Decisioni del 4 dicembre → regole 0.4.18

Riletto prima il **contenuto** di ogni voce (non il nome): 10 proposte qui sotto erano
sbagliate e sono state corrette prima della decisione.
* A6 → **AI** (non AI tools); A19 → **Software testing**; A64 Coach a team → **Leadership**;
* A28 + *Enjoy collaborating with technical teams* (dentro c'è *leading technical teams*);
  A49 solo *Joy in teamwork* e *Team-player…*; *Work collaboratively across multidisciplinary
  teams* e *Work across multi cultural teams* → **Cross-functional teams**;
* **no**: A13 (è il tema "cloud", con Cloudera e Cloudflare), A72 (un terzo sono lauree in
  comunicazione e media), E9 verso Master in Engineering (c'è il *högskoleingenjör* triennale).

La persona: **tutte le altre unioni A ed E sì, compresi i consigli** (A56 sì, A61 sì, E5 →
Proactive, E6 → Adaptability, E8 → Product ownership, E9 → Engineering school in Education,
E13 no, Metrics + KPIs no, Web applications + Web development sì). **A60**: Trustworthiness è
un tratto; trust services, TrustZone e Trust & Safety vanno in una voce **Trust services**.
E: **regole fisse anche per i lotti futuri** — le parole in `normalise_req._MERGES` (un lotto
nuovo scrive il nome concordato), i temi delle righe già salvate in `explore.OBJ_MERGES` e
`explore._merged`, i nomi dei campi delle lauree in `_FIELD_NAMES` / `edu_field`.

Trovati rileggendo l'elenco completo delle unioni, e tenuti fuori: *Intercultural* (è un
tratto: competence, openness) e *Self-organized* (organizzarsi da soli).

Trovati controllando dove il dizionario congelato (0.4.6) mette **ogni nome** che le regole
scrivono (`scratchpad/explore_review/name_check.py`), cioè la vista di un lotto futuro:
* i nomi con la sigla fra parentesi (*… (IAM)*, *(SDLC)*, *(BI)*, *(ITSM)*, *(PLM)*) uscivano
  `nuovo`, senza tema, ed Explore li scartava: le regole scrivono il nome che il dizionario
  conosce, Explore aggiunge la sigla nel nome mostrato (`explore.SHOWN_AS`);
* nomi messi nel tema sbagliato: Backend development in *frontend development*, Embedded systems
  in *systems* (scartato come generico), Operating systems in *linux systems*, Product ownership
  nel tratto *ownership*, AI agents in *ai*, Managing senior stakeholders in *stakeholders*:
  **decide la regola, non il dizionario** (`explore.OWN_ENTRY`);
* la persona, sugli stessi errori in nomi decisi prima: **Data science** (era contato in Data
  engineering), **Solution architecture** (nel tratto Solution oriented), **AI tools** e **AI
  engineering** (dentro AI) hanno la loro voce; il tratto **Structured** (scartato come generico)
  è **Structured working methods**. Lasciati: Career ambition, Technical thinking, Network
  protocols (quasi sinonimi del tema in cui finiscono).

**Soglia per categoria 0,4** (era 0,5), decisione della persona: le unioni tolgono le varianti
piccole, la mediana sale, e a 0,5 sparivano 26 voci vere (Scala, NLP, Datadog); a 0,4 nessuna
voce mostrata sparisce e ne tornano 17 (Swift, Penetration testing). Fra quelle che tornano c'era
**"And"** (39), un tema di scarti (`leergier`: and, combine, winform, prompt, vault): eliminato,
in GENERIC, con il sì della persona (**C6**).

**B, C, D — decisioni del 4 dicembre (seconda parte).** La persona: **B sì su tutte**, tranne
la B12 (**una voce sola, "Business Analyst"**: anche "business analysis" finisce lì); **C:
eliminare**; **D: rintracciare la regola, cambiarla, ottenere il risultato giusto**.
* B e C sono solo Explore (`explore.RENAMED`, `DROPPED_NAMES`, `categories.OVERRIDES`), per
  nome mostrato, così valgono anche con il dizionario nuovo. Rilette sugli item prima di
  applicarle: **"Dynamics" non è Microsoft Dynamics** (0 righe su 77: è il tratto "dynamic",
  più "dynamics" della meccanica e "dynamic routing") e **"Licensing" è software solo nel 57%**
  (autorità, dati, accordi di ricerca): tutte e due **non rinominate**. B6 e B7 hanno un
  nome solo, *Technical training*. Commit `a349ba9`, con le regole 0.4.18.
* D (regole 0.4.19, ramo `rules-0419`, prossimo giro con il dizionario 0.4.8): già lette
  giuste dalle regole di oggi e sistemate quando si rilegge l'export: D2, D3, D4, D11, D15,
  D17, D18, D23, D25. Regola nuova per: D1, D5-D10, D12, D14, D16, D19-D22, D24, D26, D27,
  D30-D34, B12. D29 solo Explore (con B e C). D13 e D28 fatte con la 0.4.18.

Nuovi da ri-analizzare (D): **D28** webhooks dentro "web" (fatto: hanno la loro voce),
**D29** Cloudera e Cloudflare dentro "cloud", **D30** lauree in comunicazione/media dentro
telecomunicazioni, **D31** `Trusted with Agile/Scrum…` = il tedesco *vertraut mit* tradotto
male (è "familiar with": l'oggetto si perde), **D32** un punto scritto da solo con la prima
parola maiuscola la legge come nome (`Test-driven development` → *Test-driven*, `Trust services` →
*Trust*; c'era già nella 0.4.17; per TDD sistemato con l'unione), **D33** `Comfortable working with
data` → *data* (la cornice, come D11), **D34** `Graduated from an engineering school` → *Graduated
in Engineering* (la lettura dei titoli, come D26). B, C e il resto di D aspettano la decisione.

Come si applica, per tipo:
* **A, B** → `_MERGES` / `soft_group` (vale anche per le righe vecchie, in `explore._merged`)
  e la tabella delle categorie;
* **C** → la lista `GENERIC` di `explore.py` (la voce sparisce, niente si perde);
* **D** → una regola o una riparazione della traduzione, con test; Explore si sistema da
  solo quando la catena di rilascio rigenera la base dell'export con le regole nuove.

---

## A. Unioni: la stessa cosa scritta in modi diversi

### Linguaggi, framework, dati
| # | Unione | Nota |
|---|---|---|
| A1 | Practice of Python (64) → **Python** | |
| A2 | NET Core (83) → **.NET** (319) | il punto perso è corretto nella 0.4.17; in alternativa tenere `.NET Core` a parte |
| A3 | GraphQL APIs (33) → **GraphQL** (81) | |
| A4 | Data analysis (273) + Data analytics (419) → **Data analytics** | come `Analytics → Data analytics` del 26/11 |
| A5 | Data Warehouse (74) + Data warehousing concepts (75) → **Data warehousing** | |
| A6 | Artificial Intelligence Tools (37) → **AI tools** (184, oggi chiamato "AI coding tools") | vedi B1 |
| A7 | Agents (88) + Agentic systems (68) → **AI agents** | |
| A8 | Agentic AI frameworks (38) → **AI agents** | più stretto di A7: sì o tenerlo a parte? |
| A9 | Comfortable working with data (37) → **Affinity with data** (34) | |

### Cloud, sicurezza
| # | Unione | Nota |
|---|---|---|
| A10 | IC/CD (74) → **CI/CD** | è il traduttore che rende il francese "CI/CD" come "IC/CD" (anche D9) |
| A11 | GitLab CI/CD (60) → **GitLab CI** (113) | |
| A12 | Cloud native architectures based on microservices (60) → **Cloud-native architectures** (145) | |
| A13 | Cloud-native development (91) → **Cloud-native architectures** | sì, o tenerli separati (architettura / sviluppo)? |
| A14 | Recovery (47) → **Disaster recovery** (51) | contesto: failover, service recovery procedures |
| A15 | OAuth2 (46) → **OAuth** (54) | |
| A16 | OWASP Top 10 (34) → **OWASP** (34) | |
| A17 | IAM (160) + Identity & Access Management (32) + Identity (157) + Access management (183) → **Identity and access management (IAM)** | `Identity` è quasi sempre "identity (and access) management" |
| A18 | NIST CSF (35) → **NIST** (87) | |

### Software engineering
| # | Unione | Nota |
|---|---|---|
| A19 | Automated testing frameworks (128) → **Test automation frameworks** (186) | |
| A20 | Version control systems (40) + Source control (32) → **Version control** (176) | Git resta a parte |
| A21 | OOP (52) → **Object-oriented programming** (199) | |
| A22 | Test-Driven Development (42) + TDD (59) → **Test-driven development (TDD)** | |
| A23 | SDLC (76) + Full software development lifecycle (76) → **Software development lifecycle (SDLC)** | |
| A24 | Backend services (113) + Backend software engineering (47) → **Backend development** (212) | |
| A25 | OS (40) → **Operating systems** (69) | |
| A26 | QA (88) + Quality assurance (114) → **Quality assurance** | |
| A27 | Multithreading (49) + Concurrency (31) → **Concurrency and multithreading** | |
| A28 | Leading development teams (39) + Leading engineering teams (34) → **Leading engineering teams** | |
| A29 | Drafting of technical documentation (50) → **Documentation** (369) | |
| A30 | Structured approach to documentation (55) → **Documentation** | è un modo di lavorare + documentazione: sì? |
| A31 | Product lifecycle management (42) + PLM (38) → **Product lifecycle management (PLM)** | |
| A32 | Mobile (49, Other; il gruppo è "mobile applications") + Mobile development (45) → **Mobile development** | |
| A33 | Application integration (36) → **System integration** (194) | |

### Strumenti, metodi
| # | Unione | Nota |
|---|---|---|
| A34 | Office tools (47) + MS Office programs (31) → **Microsoft Office** (585) | |
| A35 | Office 365 (40) + M365 (31) → **Microsoft 365** (189) | |
| A36 | SharePoint Online (32) → **SharePoint** (109) | |
| A37 | SAP ERP (32) → **SAP** (372) | SAP S/4HANA resta a parte |
| A38 | BI tools (186) + Business Intelligence (128) → **Business Intelligence (BI)** | |
| A39 | ITSM (76) + IT service management (70) → **IT service management (ITSM)** | ITIL resta a parte (è il framework) |
| A40 | IT project management (71) → **Project management** (925) | |
| A41 | Process improvement (45) → **Continuous improvement** (142) | |
| A42 | Structured work (80) → **Structured working methods** (301) | la decisione del lotto 10 su "structured approach to work" riguarda il taglio, non questa unione |
| A43 | Prior experience (42) → **Work experience** (228) | |
| A44 | Scrum Master (45) → **Scrum** (306) | ruolo → campo, come il 26/11 |
| A45 | Manage multiple tasks (48) + Manage multiple priorities (179) + Prioritize tasks (44) → **Prioritization** (252) | |
| A46 | Travel availability (39) → **Willingness to travel** (238) | |
| A47 | Permit B (55) → **Driving licence** (212) | |

### Soft skills
| # | Unione | Nota |
|---|---|---|
| A48 | → **Communication** (5.593), il destinatario o il modo nella colonna complementare: Written and verbal communication skills (420), High level of communication (72), Communicate technical concepts clearly (96), Communicate complex topics clearly (46), Explain technical concepts to non-technical audiences (35), Communicate clearly with both technical and non-technical stakeholders (39), Communication across non-technical stakeholders (84), Communication across technical teams (36), Client-facing communication (38) | la regola del 26/11 per "across non-technical stakeholders" vale solo per le righe nuove: in Explore le vecchie restano separate (verificato). Puoi escludere singoli nomi |
| A49 | → **Teamwork** (3.524): Joy in teamwork (51), Enjoy collaborating with technical teams (56), Team-player who works well in a global team (45), Work collaboratively across multidisciplinary teams (63) | come la decisione del 24/11 (team player = teamwork) |
| A50 | Solve complex problems (60) + Problem solver with creative solutions (36) → **Problem solving** (2.236) | |
| A51 | Self-employment (43) → **Autonomy** | è "Selbstständigkeit" tradotto male (anche D6) |
| A52 | Rigorous (43) → **Rigor** (418) | |
| A53 | Detailed (36, Other: "sense of detail") → **Detail oriented** (767) | la parte "Detailed knowledge of X" è un errore (D3) |
| A54 | Organised (51) → **Organizational skills** (818) | |
| A55 | Eager to learn (102) → **Willingness to learn** (418) | |
| A56 | Learn quickly (78) → **Willingness to learn** | "impara in fretta" è un po' diverso: sì? |
| A57 | Passionate about technology (37) → **Passion** (276) | |
| A58 | Focus on results (36) + Goal oriented (76) → **Results oriented** (275) | |
| A59 | Customer orientation (143) + Service orientation (50) + Meaning of service (40, Other: "sens du service") → **Customer-centric mindset** (284) | Customer service (247) resta a parte: è una funzione |
| A60 | Trustworthiness (43) → **Reliability** (386) | |
| A61 | Relationship (260: "qualités relationnelles", "bon relationnel", relationship building) + Interact with various interlocutors (37) → **Interpersonal skills** (445) | dentro c'è anche "Relationship databases" (D8) |
| A62 | Different stakeholders (49; il gruppo è "stakeholders": engagement, influence) → **Stakeholder management** (1.348) | |
| A63 | C-level (44: "communication up to C-level", "C-level executives") → **Managing senior stakeholders** (78) | |
| A64 | Coach a team (58) → **Coaching** (87) | Mentoring resta a parte |
| A65 | Lead (62: "ability to lead") + Leading teams (41) → **Leadership** (827) | "Lead developer" dentro `Lead` è un ruolo (D) |
| A66 | Propose innovative solutions (47) → **Innovation** (166) | |
| A67 | Stress-resistant (39) → **Work under pressure** (69) | |

### Lingue e titoli di studio
| # | Unione | Nota |
|---|---|---|
| A68 | The English (42) + Practice in English (35, Soft) → **English**; The Dutch (36) → **Dutch** | l'articolo è corretto nella 0.4.17 per le righe nuove |
| A69 | Degree in IT (135) → **Degree in Information Technology** (212); Bachelor in IT (132) + Bachelor in ICT (30) → **Bachelor in Information Technology** (264); Master in IT (121) → **Master in Information Technology** (145) | convenzione del 26/11: IT/ICT → Information Technology |
| A70 | Master in AI (32) → **Master in Artificial Intelligence** (57) | stessa convenzione |
| A71 | Degree in Electronics (59) → **Degree in Electronic Engineering** (58); Master in Electronics (59) → **Master in Electronic Engineering** (37); Bachelor in Electronics (35) → **Bachelor in Electronic Engineering** | stessa convenzione |
| A72 | Degree in communications technology (42) → **Degree in Telecommunications** (81) | |
| A73 | Master's (68) → **Master (any field)**; Bachelor's (45) → **Bachelor (any field)**; Bac+5 (43) → **Master (any field)**; HBO (48) → **Bachelor (any field)**; Degree programme (47) + Successful completion of studies (32) → **Degree (any field)** | titoli senza campo, scritti in un altro modo |
| A74 | Master in scientific (43) → **Master in Science** (31) | |

---

## B. Nomi o categorie sbagliati: la voce è giusta, il nome o la categoria no

| # | Oggi | Proposta | Perché |
|---|---|---|---|
| B1 | AI coding tools (184) | **AI tools** | il gruppo contiene AI tools, AI frameworks, AI-native: non solo strumenti per programmare |
| B2 | Messaging (40, Soft skills) | **Messaging systems**, Software engineering | è middleware ("messaging, event-driven architecture"), non comunicazione |
| B3 | Share (40, Tools) | **Knowledge sharing**, Soft skills | "partage des connaissances", "Wissen teilen" |
| B4 | Model production (57) | **Production systems**, Software engineering | "operating production systems at scale" |
| B5 | Data environments (46) | **Data structures** | il gruppo è "data structures": structured data, data schemas |
| B6 | Technical training in telecommunications (31, Business) | **Completed technical training**, Education | il nome viene da un caso raro: il gruppo è la formazione professionale tecnica |
| B7 | Engineering training (79, Software eng.) | **Technical training**, Education | |
| B8 | Configuration (97) | **Configuration management** | |
| B9 | Quantitative (55) | **Quantitative analysis** | |
| B10 | Mechanical (64) / Electricity (30) / Pharmaceutical skills (36) / Legal skills (30) | **Mechanical engineering / Electrical systems / Pharmaceutical industry / Legislation** | |
| B11 | Dynamics / Microsoft / IOS / Dbt / A/B / Licensing / Supplier | **Microsoft Dynamics / Microsoft technologies / iOS / dbt / A/B testing / Software licensing / Supplier management** | |
| B12 | Business Analyst (49) | **Business analysis** | ruolo → campo |
| B13 | Currently enrolled in Computer Science (33) | **Student in Computer Science** | |
| B14 | Vocational training (32), Completed commercial training (34), University entrance qualification (35), Graduated from engineering school (40), Engineering school (34) | categoria **Education** | oggi in Other / Business / Software engineering |
| B15 | Categorie: Real-time systems, SPI, R&D, Detection engineering, MCP, MacOS, Linux/Unix, SRE, Linux system administration, PCS, Computer | SE; Security & networks (con I2C, UART); Business; Security; Data & AI; Cloud & DevOps (con Windows, Linux) ×3; Tools & business software ×2 | PCS è un software di contabilità dei fondi ("two years on PCS") |

---

## C. Da eliminare: non è un requisito e non si perde niente

| # | Voce | Contesto | Si perde |
|---|---|---|---|
| C1 | **By** (34) | "Degree … or equivalent by experience": è la seconda strada d'accesso, già ignorata altrove | niente |
| C2 | **B2** (34) | "Fluency in Dutch, minimum B2 level": il livello staccato dalla lingua | niente: la lingua è già contata, e dalla 0.4.17 il livello torna sulla lingua |
| C3 | **Subject** (34) | "subject knowledge", "topics such as …" | quasi niente |
| C4 | **Support** (56) | "supporting software development", "Support for Dynamics 365" | qualche oggetto (Dynamics 365): vedi D16 |
| C5 | **Science** (48) | "scientific track record", "Scientific rigor", "helping Data Scientists" | "Scientific rigor" (→ Rigor), pochi casi |

---

## D. Da ri-analizzare: dentro c'è un requisito vero, perso da una regola o dalla traduzione

La causa si corregge una volta e non si ripresenta. La voce si svuota da sola quando la
base viene rigenerata con le regole nuove.

| # | Voce (annunci) | Cosa c'è dentro | Causa e correzione |
|---|---|---|---|
| D1 | **You** (41) | "You're comfortable with Python", "You are familiar with … Linux … Docker", "you shape the solution…" | la frase in seconda persona (`You are / You're / You possess / You have / Your`) non viene tolta: si perde Python, Linux, Docker. **Regola**: togliere la cornice, tenere l'oggetto. `You` poi sparisce |
| D2 | **Approximately** (31) | "Approximately 5 years of experience developing backend applications", "… with Microsoft Dynamics" | la regola degli anni non conosce `Approximately` / `Approx.`: l'oggetto si perde. **Regola anni** |
| D3 | **Detailed** (36) | "Detailed knowledge of AWS, GCP", "Detailed knowledge of metrics" | `detailed` non è tra le parole di livello e prende il posto dell'oggetto: **AWS e GCP persi**. **Aggiungere `detailed` = livello strong** |
| D4 | **Learning** (104) | "Strong knowledge of deep learning" → `learning` | `deep` è letto come livello ("deep knowledge") e tolto: **deep learning perso**. **Regola**: deep learning, deep tech, deep neural sono nomi |
| D5 | **Standby** (40) | "Bereitschaft für Dienstreisen / zur Weiterentwicklung / zum Schichtdienst" | il tedesco `Bereitschaft` (= disponibilità, voglia) è tradotto "Standby": sono viaggi, voglia di imparare, turni. **Riparazione della traduzione** |
| D6 | **Self-employment** (43) | "Selbstständigkeit und Belastbarkeit" | `Selbstständigkeit` (= autonomia) tradotto "Self-employment". **Riparazione della traduzione** + A51 |
| D7 | dentro **Mentality** (111) | "Mind. 5 Jahre Erfahrung in der Softwareentwicklung" → `Mind` | `Mind.` = *mindestens* (almeno): gli anni e lo sviluppo software si perdono. **Riparazione della traduzione**. Il resto di Mentality è "hands-on mentality": va bene |
| D8 | dentro **Relationship** (260) | "Bases de données relationnelles" → "Relationship databases" | il traduttore: sono **relational databases**, finiti fra le capacità relazionali (come la tua nota su Relational SQL). **Riparazione della traduzione** |
| D9 | **IC/CD** (74) | "pratiques CI/CD" → "IC/CD practices" | **Riparazione della traduzione** + A10 |
| D10 | **Availability** (149) | "Availability for travel", "for on-call rotations", "for national transfers" | l'oggetto si perde, resta "Availability" (il rilevatore `availability_lost` esiste già). **Regola**: disponibilità a viaggiare → Willingness to travel, a reperibilità → On-call duty |
| D11 | **Comfortable working** (44) | "Comfortable working in a Linux environment", "Comfortable with the full lifecycle" | la cornice `Comfortable working in/with` non viene tolta: Linux perso. **Regola** |
| D12 | **Affinity** (48) | "Affinity with or knowledge of security systems", "affinity for IoT, engineering and software development" | come D11, con `Affinity with/for … or knowledge of`. **Regola** |
| D13 | **Practice in English** (35) | "practice of English", "Smooth English", "Ease with English" | `practice` e `smooth` non sono tra le parole attorno a una lingua (`ease` aggiunto nella 0.4.17). **Regola** + A68 |
| D14 | **Team-player who works well in independently** (64), **Work independently and collaboratively** (74), **Comfortable working both independently and as part of a team** (35) | "Team-player who works well in a global team and independently", "work both autonomously and as part of a team" | sono **due** requisiti, Autonomy e Teamwork: oggi uno solo, con un nome rotto. **Regola di taglio** |
| D15 | **Structured and self-responsible way of working** (110) | "Structured, independent and solution-oriented working methods", "work independently and be proactive" | elenco di tratti: Structured working methods + Autonomy (+ Solution oriented). **Regola** (la 0.4.16 lo fa già sui lotti nuovi per "working methods") |
| D16 | **Support** (C4), **Certification** (96) | "Support for Dynamics 365", "Certification … in Cisco, Palo Alto" | la cornice prende il posto del nome. **Regola** (il rilevatore `certification_key` esiste già) |
| D17 | **Analytical thinking and problem-solving skills** (97), **Analytical and creative problem-solving skills** (48) | due tratti in una frase | la 0.4.16 li separa già sui lotti nuovi: le righe vecchie dell'export si correggono rigenerando la base |
| D18 | **C/C++** (155), **JavaScript/TypeScript** (81), **ETL/ELT** (121), **AI/ML** (146), **Agile/Scrum** (98) | due nomi con la barra | la tua regola ('/' tra nomi = separati) la fanno già le regole nuove; la base dell'export è ancora vecchia: **rigenerare** |
| D19 | **In** (75, gruppo "abitur") | frammenti "in" ("Experience working in or with GSI companies") + **Profinet/PROFINET** (20 righe), Alation, Perennial, "concise" | due cause: il taglio di "working in or with X" lascia "in"; i nomi sconosciuti sono finiti per somiglianza nel tema "abitur". **Regola di taglio** + `in` fra i GENERIC; Profinet tornerà al prossimo dizionario |
| D20 | **Power** (34, Soft skills) | "power systems" (energia), "powerquery" (→ Power Query), "Convincing power" (→ Influencing) | tre cose diverse in un tema; separarle |
| D21 | **Energy** (77) | "Energy sector experience" e "High energy and low ego" | settore + entusiasmo: separarli |
| D22 | **Training** (186) | "training capabilities" (insegnare) e "Completed technical training" (titolo) | separarli |
| D23 | **Writing** (348) | quasi tutto "writing skills", ma anche "Ability to write code" | piccolo: "write code" → Coding |
| D24 | **Conceptual skills** (154) | anche "sens du détail" non tradotto | → Detail oriented |
| D25 | **Academic** (201) | "university degree", "College", "academic track record" | per lo più titolo senza campo → Degree (any field); "academic track record" resta |
| D26 | **Training in computer science** (187) | "Tertiary degree in computer science", "Graduated in computer science" (= Degree in CS) e "Completed training in computer science" (formazione professionale) | la lettura dei titoli non conosce "Graduated in X", "Tertiary degree in X". **Regola titoli** |
| D27 | **PCS** (141) | il software PCS e "configuration of PCs" | la ricerca senza maiuscole unisce PCS e PCs. Piccolo |

---

## E. Serve una tua decisione

| # | Domanda | Contesto |
|---|---|---|
| E1 | **Luoghi**: EU (134), UK (72), Luxembourg (38), Spain (38), Switzerland (33). Una voce unica "Right to work / location" con il paese in colonna, toglierli, o lasciarli? | "Legal right to work in UK", "Must be based in UK", "EU national", "Experience in at least two of the target markets (… Spain …)". È la decisione aperta n. 3 del piano |
| E2 | **Voci di una parola, troppo vaghe per un lettore**: Application (406), Implementation (112), Delivery (142), Execution (48), Dependencies (42), Developer (80), Product (243), Project (166), Domain (48), Interfaces (98), Quality (213), Lifecycle management (110), Performance (129), Transformation (168), Work effectively (128). Eliminarle (GENERIC) o tenerle? | sono richieste vere ma senza oggetto ("Experience in implementation", "delivery roles", "application support"). Proposta: eliminarle tutte tranne Quality (→ Quality assurance?) e Transformation (→ Digital transformation?) |
| E3 | Tenere queste di una parola? Maintenance, Strategy, Research, Operations, Best practices, Workflows, Policies, Tracking, Packaging, Supervision, Clustering, Scalable (→ "Scalability"), Administrative (→ "Administration"), Validation, Verification | sembrano aree vere; proposta: tenerle |
| E4 | IT security (157) → Cybersecurity (543)? | "Security" generico resta a parte (decisione del 26/11) |
| E5 | Proactive (790) + Initiative (443) + Self-starter (46): una voce sola? | |
| E6 | Adaptability (261) + Flexibility (259): una voce sola? | |
| E7 | Precision (58) → Detail oriented? | "Curiosità, precisione e voglia di imparare" |
| E8 | Product Owner (103): ruolo → campo. "Product ownership", o dentro Product management? | |
| E9 | Engineering school + Graduated from engineering school (74) → **Master in Engineering**? | "école d'ingénieurs (Bac+5)", "Civilingenjör" sono titoli di livello master |
| E10 | Degree / Bachelor / Master in Business (77/91/101) → … in Business Administration (225/107/55)? | |
| E11 | Degree / Bachelor / Master in Information Security (33/59/45) → … in Cybersecurity (33/52/56)? | |
| E12 | Degree in Informatics (47) → Degree in Computer Science? | Informatics = Computer Science; Business Informatics resta a parte |
| E13 | Degree in data (33), Master in Data (37): → Data Science o lasciarli? | "Bac+5 training in Data", "Degree in data management" |
| E14 | Altre coppie dubbie: Large datasets + Big Data; AI-driven → AI; Metrics + KPIs; Cross-functional teams + Work cross-functionally; Customer-facing technical role + Client-facing; Meet deadlines → Time management; Leading projects → Project management; Manage multiple projects simultaneously → Prioritization; International + Multicultural environment (+ Work across multi cultural teams); Electricity → Electrical Engineering; Sales cycles → Sales; Web applications + Web development; Embedded software + Embedded systems; Linux system administration → Linux | dimmi sì/no per ciascuna |
