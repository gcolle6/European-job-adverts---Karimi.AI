# Il mio ruolo nel progetto Karimi, e il percorso verso ML engineer

Note del 2026-12-01. Il manuale operativo, con comandi e procedure, è
`deploy/MANUALE.md`.

## Il ruolo di oggi

**Data Product Manager, con un forte lato da Data Scientist (NLP).** Su un CV o
su LinkedIn: **Data Product Lead (NLP)**.

**Perché product:**

* decido cosa deve fare il servizio: le convenzioni di conteggio, cosa è un
  requisito, le soglie di Explore;
* decido la soglia di qualità per andare avanti (verde, giallo, rosso);
* tengo il rapporto con Karimi, il partner dei dati;
* scelgo cosa mostrare sul sito e a chi;
* porto il lavoro fuori, con gli articoli su Substack.

**Perché data science / NLP:**

* il cuore del lavoro è trasformare testo libero in dati confrontabili:
  spezzare le frasi, normalizzare, raggruppare con embedding;
* misuro la qualità in modo serio: revisione umana alla cieca, campioni
  casuali, sviluppo separato dalla misura, intervalli di confidenza;
* faccio domande di ricerca con ipotesi decise prima di guardare i dati.

**Cosa non è, oggi:**

* **ML Engineer o Software Engineer**: codice, deploy su GCP e API li scrive
  l'assistente; io decido e verifico;
* **Data Annotator**: le 100 righe a lotto sono la misura del sistema e
  cambiano le regole, non un lavoro di etichettatura ripetitiva.

**Se voglio spingere un lato:**

* **Product Manager**: il ciclo per lotto, le decisioni, il sito, il partner;
* **Data Scientist o Research Analyst**: le ipotesi su core e shell, l'ESCO,
  le misure di qualità;
* **Analytics Engineer**: no, il lavoro è più a monte, sul significato dei dati.

## Quando potrei dirmi ML engineer

Quando so costruire, mettere online e tenere in piedi il sistema da solo, non
solo decidere cosa fa. Il progetto ha già tutti i pezzi di quel lavoro:

* **servire il modello**: l'API su Cloud Run, con embedding e dizionario caricati;
* **pipeline**: i job del lotto e del controllo, con il modello giudice dentro;
* **versioni**: regole e dizionario numerati, file congelati con impronta,
  ritorno alla versione prima;
* **rilascio controllato**: test, confronto prima/dopo, parità e qualità prima del deploy;
* **monitoraggio**: colore per run, allarmi, la sweep che trova i job morti;
* **vincoli reali**: dati solo in UE, chiave in Secret Manager, costi.

**Il punto debole del titolo**: qui non si addestrano modelli. Si usano
embedding già pronti, regole e un giudice locale. I nomi più onesti:

* **ML Engineer (NLP)**, se metto avanti produzione e affidabilità;
* **AI Engineer**, il nome di mercato per chi costruisce sistemi con embedding
  e LLM senza addestrarli;
* **MLOps Engineer**, se il lavoro diventa soprattutto rilascio e monitoraggio.

Nei colloqui per questi ruoli di solito ci sono un test di codice in Python e
una domanda di system design ("come serviresti 10.000 annunci al giorno?").
Questo progetto è l'esempio da portare, se so spiegarne ogni pezzo.

## Pronto quando

- [ ] rifaccio il deploy da zero su un progetto di prova;
- [ ] trovo dai log perché un job è fallito e lo sistemo;
- [ ] cambio una regola e la rilascio con test e confronto letti;
- [ ] torno alla versione prima in meno di cinque minuti;
- [ ] dico quanto costa un lotto e dove si potrebbe risparmiare;
- [ ] spiego a voce perché Cloud Run e non una macchina sempre accesa, perché
      il dizionario è congelato, perché il giudice gira dentro il job.

Gli esercizi per arrivarci, in quattro livelli, sono nella sezione 6 di
`deploy/MANUALE.md`. Il primo: mandare io il lotto 14 con
`sh deploy/send_batch.sh 14`.
