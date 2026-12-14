# Manuale: guidare il servizio da ML engineer

Scritto il 2026-12-01 per chi prende in mano produzione, rilasci e lotti.
Tutti i comandi si lanciano da Git Bash nella cartella del progetto, salvo dove
è scritto PowerShell. Gli script stanno in `deploy/`.

---

## 1. La mappa: cosa gira e dove

| Pezzo | Dove gira | Cosa fa | File |
|---|---|---|---|
| Regole | qui, nel codice | spezzano e normalizzano i requisiti | `karimi/atomise.py`, `karimi/normalise_req.py` |
| Libreria | ovunque | `process()`: traduce, spezza, normalizza, cerca nel dizionario | `karimi_normalise/` |
| Dizionario | bucket `…-dictionaries` | gruppi e topic congelati, una versione non si tocca più | `karimi_normalise/freeze.py` |
| API | Cloud Run, servizio `karimi-api` | riceve i lotti, risponde a sito e chiamanti | `karimi_normalise/api.py` |
| Lotto | Cloud Run, job `karimi-batch`, 4 task | elabora gli annunci, ogni task lo stesso numero di pezzi (al massimo 500 annunci l'uno) | `karimi_normalise/job.py` |
| Controllo | Cloud Run, job `karimi-check`, 4 task | Inspector, giudice (ogni task un quarto delle domande), colore, aggiorna Explore | `karimi_normalise/check.py` |
| Sweep | Cloud Run, job `karimi-sweep`, ogni giorno alle 06:00 | trova i job morti, recupera Explore | `check.sweep` |
| File dei lotti | bucket `…-jobs` | `jobs/` si cancella dopo 30 giorni; `explore/` e `reviews/` restano | `deploy/lifecycle.json` |
| Immagini | Artifact Registry `karimi` | `karimi:<diz>` per API e lotto, `karimi-check:<diz>` con il giudice; sotto, le basi `karimi-base` e `karimi-check-base` (librerie e modelli, fatte una volta) | `deploy/Dockerfile*` |
| Chiave API | Secret Manager `karimi-api-key` | la legge solo il servizio | — |
| Log | bucket di log `karimi-eu`, 30 giorni | tutto quello che i job scrivono | — |
| Sito | Lovable | legge `/v1/metrics` e `/v1/explore` | repo `karimi-normalise-site` |

Tutto è in `europe-west1`. Senza un'organizzazione Google nessuna regola blocca
le altre regioni: la regione è scritta su ogni comando, e va sempre scritta.

**Il viaggio di un lotto.**

1. `external_job.py` crea un job (`POST /v1/jobs`), carica gli annunci, lo avvia.
   Ogni annuncio porta la sua famiglia (`family`): dal 09/12 `strategy-and-consulting`.
2. L'API lancia `karimi-batch`, quattro task insieme: ognuno elabora lo stesso numero
   di pezzi (`job.chunk_size`: 1.000 annunci = 4 pezzi da 250), l'ultimo che finisce
   unisce i risultati. Su una macchina erano 12 minuti ogni 1.000 annunci (lotto 17).
   Su quattro, misurato il 10/12: la base strategy, 8.595 annunci (46% delle voci
   tradotte), in 37 minuti; i pezzi erano ancora da 500 fissi e l'ultimo ha girato da
   solo per 7 minuti. Corretto lo stesso giorno.
3. Il lotto lancia `karimi-check`, quattro task insieme: ognuno avvia il suo giudice e
   fa un quarto delle domande; il task 0 raccoglie le risposte, poi Inspector, stima
   degli errori e colore (verde <3%, giallo 3-6%, rosso >6%). Il giudice scrive il
   motivo solo dove risponde DIFFERENT. Prima, su una macchina sola: 30-50 minuti.
4. Se il controllo passa, gli annunci entrano in Explore (`explore.contribute`)
   e Explore si ricostruisce: una vista per famiglia e una per tutte insieme.
   Il sito lo vede entro un minuto.

## 2. Accessi e programmi sulla tua macchina

| Cosa | Come |
|---|---|
| Account Google con i permessi | `gcloud auth login` (una volta) |
| Progetto predefinito | `gcloud config set project karimi-normalise-2026` |
| `gcloud` in Git Bash | `export PATH="$PATH:/c/Users/giaco/AppData/Local/Google/Cloud SDK/google-cloud-sdk/bin"` |
| Python | `C:\Users\giaco\AppData\Local\Programs\Python\Python311\python.exe` |
| Il giudice locale (serve alla catena di rilascio) | `~/.docker/bin/inference/llama-server.exe -m model/judge.gguf --port 8080 -c 8192` |
| Push su GitHub | solo da PowerShell: `git -c credential.interactive=never push` |

Le immagini Docker non si costruiscono qui: le costruisce Cloud Build in UE
(`deploy/cloudbuild*.yaml`). Docker locale serve solo per il giudice.

## 3. I comandi di tutti i giorni

| Comando | Cosa fa | Cambia qualcosa? |
|---|---|---|
| `sh deploy/status.sh` | versioni online, revisione attiva, immagini dei job, ultime esecuzioni, errori delle ultime 24 ore | no |
| `sh deploy/send_batch.sh 1` | manda il lotto strategy 1 (1.000 annunci; il 2 è il resto, 3.297) e aspetta risultato e controllo | sì: un job in produzione |
| `bash deploy/release_chain.sh 0.4.16 0.4.6` | costruisce e misura il dizionario nuovo da zero, in locale (~40 min) | solo file locali |
| `bash deploy/extend_chain.sh 0.5.0` | estende il dizionario 0.4.9 con la base strategy, in locale (~1,5 ore) | solo file locali |
| `bash deploy/ship.sh 0.4.16 0.4.6 14` | catena + deploy + controllo versione + lotto, tutto di fila (~2 ore) | sì: tutto |
| `python "New project/rule_diff.py" …` | ogni frase che una modifica delle regole cambia | no |

## 4. Procedure

### A. Il giro di un lotto

1. La revisione delle 100 righe su Metrics.
2. Le regole nuove, una per tipo di errore, con i casi nei test (`tests/test_rules_0xxx.py`).
3. Il confronto prima/dopo, letto riga per riga:
   ```
   git worktree add ../wt-base <commit dell'ultimo rilascio>
   python "New project/rule_diff.py" save base 1-12 3000 --code C:/Users/giaco/OneDrive/Desktop/wt-base
   python "New project/rule_diff.py" save base13 13 4000 --code C:/Users/giaco/OneDrive/Desktop/wt-base
   # dopo le modifiche:
   python "New project/rule_diff.py" diff base 1-12 3000
   python "New project/rule_diff.py" diff base13 13 4000
   ```
   Il lotto appena rivisto è lo sviluppo, i lotti prima sono il controllo.
   Una riga cambiata che non si sa spiegare è una regressione finché non si dimostra il contrario.
4. Tutti i test: `python -m pytest tests -q` (~7 minuti).
5. La versione: `RULES_VERSION` e `RULES_FINGERPRINT` in `karimi_normalise/versions.py`,
   una voce in `karimi_normalise/CHANGELOG.md`. Il test dell'impronta fallisce finché non sono aggiornati tutti e due.
6. Commit, poi `bash deploy/ship.sh <regole> <dizionario> <lotto>`.
7. Il colore del lotto in `New project/output/new_postings/batch_NN/client_log.jsonl`.
8. I dati di Explore rifatti dalla catena: commit e push nel repo del sito,
   poi Publish → Update su Lovable.

### A2. Una famiglia nuova (strategy & consulting, dal 09/12)

Il dizionario non si rifà da zero: si estende. Lo 0.4.9 resta tutto com'è, e si
aggiunge solo quello che non sa collocare (`New project/extend_dictionary.py`).

1. Il file dell'export nella cartella del progetto (copiato, mai spostato, da VentuReka).
2. La base sul cloud: prima il codice nuovo online (passo 20 con il dizionario di adesso,
   `DICT_VERSION=0.4.9`), poi `sh deploy/send_batch.sh base`: i primi 8.595 annunci
   dell'ordine dei lotti (2/3), sui 4 task, senza controllo e senza Explore (~25 minuti).
   Il client si rifiuta se l'API online non conosce i job base. In locale la stessa cosa
   richiede ore quando il computer è occupato (09/12).
3. Il codice committato, il giudice locale acceso, poi `bash deploy/extend_chain.sh 0.5.0`:
   usa i risultati del job base e costruisce il dizionario. Gli annunci della base
   entrano in Explore come l'export di agosto.
4. Il deploy: il passo 20 con `DICT_VERSION=0.5.0`, poi la base di Explore nel bucket
   (la vecchia salvata prima, gli ultimi due comandi della catena lo dicono).
5. Il sito: commit e push del menu delle famiglie.
6. `sh deploy/send_batch.sh 1`: i 1.000 annunci dopo la base. La sweep non ha il giudice, quindi
   i requisiti strategy nuovi restano in `Other` finché il controllo di un lotto non li nomina:
   il Publish su Lovable dopo il controllo del lotto 1. Poi revisione, regole, lotto 2.

### B. Quale passo di `gcp_setup.sh` usare

| È cambiato… | Passo | Cosa rifà |
|---|---|---|
| regole e dizionario (il caso normale) | `20` | tutte e due le immagini, API e tutti i job |
| solo le regole, stesso dizionario | `19` | immagine dell'API e del lotto |
| solo il controllo o Explore (`check.py`, `explore.py`, `errors.py`) | `18` | immagine del controllo, job check e sweep |

Sempre con le variabili davanti:
`PROJECT_ID=karimi-normalise-2026 DICT_VERSION=0.4.5 RULES_VERSION=0.4.15 sh deploy/gcp_setup.sh 18`

Dopo il passo 18, per vedere subito Explore ricostruito senza aspettare un lotto:
`gcloud run jobs execute karimi-sweep --region=europe-west1 --args=--sweep,--explore --wait`

### C. Tornare indietro

**L'API**, in un minuto, senza ricostruire niente:
```
sh deploy/status.sh                       # il nome delle revisioni
gcloud run services update-traffic karimi-api --region=europe-west1 --to-revisions=karimi-api-00027-s2l=100
curl -s https://karimi-api-166523545713.europe-west1.run.app/health
```
Quando il problema è risolto e hai fatto un nuovo deploy:
`gcloud run services update-traffic karimi-api --region=europe-west1 --to-latest`.
Finché il traffico è fissato su una revisione, un deploy nuovo NON riceve traffico.

**I job** puntano a un'immagine. Si rimettono su quella della versione prima:
```
gcloud run jobs update karimi-batch --region=europe-west1 --image=europe-west1-docker.pkg.dev/karimi-normalise-2026/karimi/karimi:0.4.4
```
Attenzione: il passo 19 ricostruisce la stessa etichetta con regole nuove, quindi
un'etichetta non garantisce le regole. Dopo ogni ritorno controlla `/health`.
Il ritorno completo è il passo 20 con i numeri vecchi: il dizionario vecchio è
ancora nel bucket, una versione congelata non si cancella.

### D. Un job è fallito

1. `sh deploy/status.sh`: quale job, quando, FAILED.
2. I log di quel lotto (l'id è in `client_log.jsonl`), da PowerShell:
   ```
   $sdk = "C:\Users\giaco\AppData\Local\Google\Cloud SDK\google-cloud-sdk"
   & "$sdk\platform\bundledpython\python.exe" "$sdk\lib\gcloud.py" logging read 'jsonPayload.job="c592a2cf52dd6fb0"' --freshness=2d --project=karimi-normalise-2026
   ```
3. I casi già visti:
   * `karimi_judge_not_started`: il giudice non è partito entro 3 minuti (memoria, immagine);
   * timeout: lotto 24 ore, controllo 1 ora, sweep 20 minuti;
   * memoria: lotto e controllo hanno 8 GB, la sweep 4 GB. Con 1 GB la sweep è finita
     senza memoria il 10/12 (`Out-of-memory event` nel log), quando Explore è passato
     da una vista a tre (tutte le famiglie, poi una per famiglia);
   * un download interrotto lato client: rilancia `external_job.py … --job <id>`,
     che riprende senza rifare il lotto.
4. Un lotto **rosso non è un job fallito**: è un risultato. Il job finisce bene,
   il colore è in `check.json`, e Explore non prende quegli annunci.

### E. I costi

Il budget del progetto avvisa al 50%, 90% e 100% (passo 2 di `gcp_setup.sh`).
Le cifre sono in Console → Fatturazione → Report, filtrate per servizio.
Cosa costa, dal più al meno:

* il controllo: 4 task da 4 CPU; prima era un task per 30-50 minuti, ora quattro per
  circa un quarto del tempo, più un minuto ciascuno per avviare il giudice;
* le immagini: Cloud Build su `E2_HIGHCPU_8`. Dal 09/12 le basi (librerie, modelli,
  llama.cpp) si costruiscono solo quando cambiano; un deploy normale rifà solo codice
  e dizionario. Prima: ~11 minuti l'immagine principale e ~9 quella del controllo, ogni volta;
* il lotto: 4 task da 4 CPU, ognuno un quarto dei pezzi;
* l'API: zero istanze quando nessuno la chiama (`--min-instances=0`). La prima
  chiamata dopo una pausa è lenta, ed è il motivo dei 120 secondi di attesa negli script.
* la prova dei modelli aperti (sezione F): ~1,3 $ l'ora solo mentre la GPU è accesa,
  ~0,7 $ al mese per i modelli nel bucket finché non lanci `purge`.

### F. La prova dei modelli aperti (dal 12/12)

Misura se un modello aperto divide le voci `llm` meglio delle regole. È solo una
misura: in produzione non cambia niente. Il programma è `New project/llm_bench.py`,
la GPU è un servizio Cloud Run **privato** in Belgio (`deploy/llm_bench.sh`).

1. `sh deploy/llm_bench.sh 1`: bucket dei modelli e account che li può solo leggere.
2. `sh deploy/llm_bench.sh 2`: Cloud Build scarica llama.cpp e i 4 modelli (~36 GB),
   ognuno controllato con la sua impronta (`deploy/llm_bench_models.txt`). 15-20 minuti.
3. `sh deploy/llm_bench.sh 3`: accende il servizio con una GPU L4. Si spegne da solo
   dopo ~15 minuti senza richieste; carica un modello alla volta.
4. Le domande ai modelli e il conteggio li lancia `llm_bench.py` (`ask`, `score`).
5. Alla fine: `sh deploy/llm_bench.sh down` (niente più GPU), poi `purge` se i
   modelli non servono più.

Le risposte giuste si scrivono e si bloccano (`freeze`, impronta sha256) **prima**
che un modello giri; le istruzioni si scrivono sulla metà "sviluppo", il voto si
legge sulla metà tenuta da parte.

## 5. Trappole già trovate

* **`gcloud.cmd` e `>`**: sulla tua macchina un filtro come `severity>=ERROR`
  diventa un redirect e la query gira sbagliata. Una risposta vuota non prova niente.
  Usa `lib/gcloud.py` con il Python di gcloud, come fanno `status.sh` e `send_batch.sh`.
* **La regione**: un bucket senza `--location` finisce negli USA, un build senza
  `--region` gira in `global`. Mai toglierla.
* **La chiave API**: mai stamparla, mai sulla riga di comando. Solo in `KARIMI_API_KEY`.
* **Heredoc in bash**: `\b` e `\s` arrivano sbagliati a Python. I file `.py` si scrivono con l'editor.
* **Fine riga Windows**: un file scritto da Python con `write_text` ha CRLF e Prettier
  lo segnala riga per riga. Nel repo del sito non lanciare mai `prettier --write src`:
  solo i file che hai cambiato.
* **Percorsi in Git Bash**: un argomento che inizia con `/` diventa un percorso Windows.
  `MSYS_NO_PATHCONV=1` davanti al comando.
* **`python3`** sulla tua macchina è un finto Python dello Store: usa il percorso completo.
* **Un dizionario congelato non si rifà**: si sceglie il numero dopo.
  `release_chain.sh` si ferma da solo.
* **`rule_diff.py --code`** vuole un percorso assoluto.

## 6. Il percorso: quattro livelli

Ogni livello si chiude quando lo fai da solo, dall'inizio alla fine, senza aiuto.

**Livello 1. Leggere.**

* Lancia `status.sh` e spiega ogni riga.
* Apri `check.json` del lotto 13 e ritrova il 4,34%: da quali tre parti viene?
* Trova nei log le righe del controllo del lotto 13.
* Disegna il viaggio di un lotto senza guardare la sezione 1.

**Livello 2. Operare, con la rete sotto.**

* Manda tu il lotto 14 con `send_batch.sh`.
* Ricostruisci Explore con la sweep (`--sweep,--explore`) e controlla `/v1/explore`.
* Fai un ritorno indietro dell'API su una revisione vecchia e poi `--to-latest`:
  due minuti, e l'avrai fatto una volta prima di averne bisogno.

**Livello 3. Cambiare.**

* Una regola piccola dalla tua prossima revisione: test, `rule_diff`, versione,
  `ship.sh`. È il giro completo.
* Una modifica al controllo (per esempio una soglia in `explore.py`) con il passo 18.

**Livello 4. Da zero.**

* Un progetto GCP di prova con un budget piccolo. I passi 1-14 di
  `gcp_setup.sh` con un altro `PROJECT_ID`, uno alla volta, leggendo ogni comando
  prima di lanciarlo. Poi cancella il progetto.
* Qui impari IAM: perché due account di servizio, perché l'API può avviare il
  lotto e il lotto il controllo, e niente altro.

## 7. Cosa studiare, nell'ordine in cui serve

| Tema | Perché qui | Dove |
|---|---|---|
| Docker | le due immagini, il giudice dentro il controllo | documentazione Docker, "Get started" |
| Cloud Run: servizi e job | l'API è un servizio, lotto/controllo/sweep sono job | documentazione Google Cloud Run |
| IAM e account di servizio | chi può fare cosa | Google Cloud Skills Boost, percorsi su IAM |
| Cloud Logging | trovare un errore in un job | Logging query language, documentazione Google |
| FastAPI | `api.py` | il tutorial ufficiale di FastAPI |
| pytest | 793 test, e come scriverne uno | documentazione pytest |
| git worktree | il confronto prima/dopo | `git help worktree` |
| Embedding e coseno | gruppi a 0,90, topic a 0,80 | documentazione sentence-transformers |
| Misurare un modello | precisione, richiamo, intervallo di Wilson, revisione alla cieca | *Designing Machine Learning Systems*, Chip Huyen |
| MLOps in generale | rilasci, monitoraggio, ritorni indietro | il corso gratuito *Made With ML*, Goku Mohandas |

## 8. Pronto quando

- [ ] rifai il deploy da zero su un progetto di prova;
- [ ] trovi dai log perché un job è fallito e lo sistemi;
- [ ] cambi una regola e la rilasci con test e confronto letti;
- [ ] torni alla versione prima in meno di cinque minuti;
- [ ] dici quanto costa un lotto e dove si potrebbe risparmiare;
- [ ] spieghi a voce perché Cloud Run e non una macchina sempre accesa, perché il
      dizionario è congelato, perché il giudice gira dentro il job.
