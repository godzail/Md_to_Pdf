# Markdown‑to‑PDF Converter — Guida utente

Utility Python leggera per trasformare documenti Markdown in file PDF. Progettata per elaborare in blocco intere directory mantenendo la struttura, con impostazioni predefinite sensate e facili sovrascritture. È possibile usare la libreria direttamente oppure eseguire il runner da riga di comando incluso.

Questa guida copre l’installazione, la configurazione, l’uso, l’API e la risoluzione dei problemi e contiene anche un’analisi approfondita delle scelte implementative e dei casi limite. Gli esempi assumono che si utilizzi `uv` (il gestore d’ambiente consigliato dal progetto).

---

## 1. Panoramica

- **Obiettivo:** convertire file `.md` in `.pdf` con stile uniforme e opzionale tabella dei contenuti.
- **Moduli principali:** `src/md_to_pdf.py` (logica di conversione) e `_main.py` (runner).
- **Dipendenze:** Python 3.13+, PyMuPDF per il rendering HTML→PDF e le classi helper di `markdown_pdf`.

Flusso di alto livello: il runner legge le impostazioni, individua i file markdown, chiama `convert_md_file` per ciascuno e scrive i PDF di output replicando l’albero di input.

---

## 2. Requisiti e installazione

1. Clona il repository e apri PowerShell nella cartella di lavoro.
2. Assicurati di avere Python 3.13+ installato. Il progetto usa `uv` per gestire l’ambiente virtuale. Se non è presente, installalo con `pip install uv`.
3. Crea e popola l’ambiente virtuale:

   ```powershell
   python -m venv .venv             # crea il venv
   .\.venv\Scripts\Activate.ps1  # attiva su Windows
   uv install                       # installa le dipendenze da pyproject.toml
   uv run pip install -e .          # installazione in modalità editable
   ```

4. D’ora in poi, prefissa i comandi con `uv run` per usare l’interprete e le librerie corrette.

> _Suggerimento:_ eseguire `uv run _main.py --help` dopo l’installazione dovrebbe mostrare un messaggio di aiuto, confermando la corretta configurazione.

---

## 3. Configurazione

`_main.py` carica un file TOML tramite `src.config.config.get_cached_settings`. Il file predefinito è `config.toml` nella radice del workspace. Puoi indicarne uno diverso con `--config`.

### Chiavi richieste

```toml
md_folder_path = "docs"      # directory da scansionare per i file .md
pdf_folder_path = "build/pdf" # dove scrivere i PDF risultanti
```

### Tabella conversione

```toml
[conversion]
recursive = true        # attraversa le sottodirectory
toc_level = 2           # livello massimo delle intestazioni in TOC; 0 disabilita
optimize = true         # esegue l’ottimizzazione PDF integrata
use_default_style = true # inietta il CSS predefinito
# css_file = "mio.css"  # aggiunge un foglio di stile aggiuntivo
# image_root = "assets" # sovrascrive la radice delle immagini
```

### Logging

```toml
[logging]
level = "INFO"         # livello di log Python standard
```

_Ordine di priorità:_ opzioni CLI > variabili d’ambiente (se presenti) > `config.toml` > valori predefiniti.

---

## 4. Esempi rapidi

Converti ogni markdown nella cartella configurata:

```powershell
uv run _main.py
```

Converti una directory specifica:

```powershell
uv run _main.py docs            # usa pdf_folder_path predefinito
uv run _main.py docs out/pdf    # sovrascrive input e output
```

Escludi la ricorsione e disabilita l’ottimizzazione:

```powershell
uv run _main.py docs out --non-recursive --no-optimize
```

Usa un file di configurazione personalizzato:

```powershell
uv run _main.py --config percorsi/custom.toml
```

---

## 5. Riferimento riga di comando

Il runner incapsula la libreria; i flag principali sono inoltrati.

| Opzione | Significato |
|---------|-------------|
| `-n`, `--non-recursive` | Solo file in primo livello |
| `--toc-level N` | Profondità TOC (0 disattiva) |
| `--no-optimize` | Salta l’ottimizzazione PDF |
| `--css-file PATH` | CSS aggiuntivo da appendere |
| `--no-default-style` | Non iniettare il CSS predefinito |
| `--image-root PATH` | Base per risolvere le immagini |
| `--config PATH` | File TOML da caricare |
| `--help` | Mostra l’uso |

I flag passati tramite CLI hanno precedenza sulle impostazioni di configurazione.

---

## 6. API della libreria

Le funzioni di conversione sono esposte per l’uso programmatico.

```python
from pathlib import Path
from src.md_to_pdf import (
    convert_md_file, convert_directory
)

# singolo file
convert_md_file(
    Path('doc.md'),
    output_path=Path('build/doc.pdf'),
    toc_level=2,
    optimize=True,
    user_css=None,
    image_root=None,
)

# intera directory
convert_directory(
    Path('docs'),
    recursive=True,
    toc_level=2,
    optimize=True,
    user_css=None,
    image_root=None,
)
```

### Parametri

- `md_path` / `directory`: `Path` al markdown sorgente.
- `output_path`: `Path` opzionale per un singolo file.
- `toc_level` (`int`): livello massimo dell’intestazione per il TOC.
- `optimize` (`bool`): esegue l’ottimizzazione PDF.
- `user_css` (`str`|`None`): testo CSS aggiunto allo stile predefinito; ignorato se `use_default_style=False`.
- `image_root` (`Path`|`None`): base per URL immagine relative; per default è la directory padre del markdown.

> _Nota:_ `convert_directory` invoca internamente `convert_md_file` per ogni file `.md` individuato.

---

## 7. Stile e CSS

È incorporato un foglio di stile minimo (`_default_css()` in `src/md_to_pdf.py`). È mirato alla subset limitata di HTML/CSS supportata da PyMuPDF e evita selettori complessi.

Per personalizzare:

- Includi con `--css-file` o il parametro `user_css`.
- Fornisci un foglio completo e disabilita quello predefinito con `--no-default-style`.

**Attenzione:** regole CSS non supportate possono essere ignorate silenziosamente o causare problemi di layout. Evita pseudo‑classi, font personalizzati e media query avanzate.

> _Suggerimento:_ mantieni il CSS sotto le 500 righe per un parsing più veloce.

---

## 8. Ancore, link e TOC

I link interni (`[testo](#ancora)`) vengono sanitizzati prima del rendering perché PyMuPDF genera un’eccezione se l’ID di destinazione manca. L’implementazione attuale rimuove tutti i link con una regex e ritenta con `toc_level=0` se il renderer si lamenta. Il risultato è una TOC senza voci cliccabili e ancore interne eliminate.

### Raccomandazioni

- Assicurati che le intestazioni abbiano ID coerenti (es. `# Titolo` → `#titolo`).
- Evita link interrotti; la conversione li potrebbe eliminare senza avviso.
- Possibili miglioramenti futuri includono mappare le ancore ai segnalibri PDF o avvisare quando i link vengono rimossi.

---

## 9. Immagini e percorsi delle risorse

Per impostazione predefinita, gli URL di immagini relative (`![alt](immagini/foo.png)`) sono risolti rispetto alla directory padre del file markdown. Convertendo un albero di directory, ogni file usa la propria base. Puoi sovrascrivere questo comportamento con l’opzione globale `--image-root`.

Caso limite: se converti file annidati con un unico `image_root`, assicurati che tutti i percorsi relativi puntino a quella radice (es. `../assets`).

---

## 10. Gestione errori e ritenti

Il codice cattura eccezioni PyMuPDF durante il rendering. Se il messaggio contiene "No destination with id", il convertitore ritenta con `toc_level=0` perché il problema deriva spesso dai link del TOC. Altri errori vengono rilanciati e interrompono l’esecuzione a meno che l’utilizzatore non li gestisca.

Non esiste un flag `--skip-on-error`; in modalità batch la conversione si ferma al primo errore non gestito. Puoi avvolgere `convert_directory` in un blocco try/except quando usi l’API.

---

## 11. Considerazioni sulle performance

Il rendering è monothread e avviene in memoria. Documenti molto grandi o alberi profondi consumano memoria proporzionale al DOM HTML. Per la maggior parte dei casi d’uso va bene, ma:

- Convertire centinaia di file può richiedere minuti.
- Input markdown >50 MB possono superare i limiti interni di PyMuPDF.

Possibili miglioramenti futuri:

1. Aggiungere un pool di worker con concorrenza configurabile.
2. Serializzare le sezioni su disco invece di costruire tutto il DOM.
3. Offrire flag `--fail-fast` e `--summary-report` per raccogliere i risultati per file.

---

## 12. Conservazione della struttura delle directory

`_main.py` preserva il percorso relativo di ogni file markdown quando scrive nella directory di destinazione. Ad esempio:

```
docs/foo/bar.md  → build/pdf/foo/bar.pdf
```

La directory di output viene creata automaticamente. I PDF esistenti vengono sovrascritti senza avviso.

---

## 13. Risoluzione dei problemi

- **"No destination with id"**: ritenta il file incriminato con `toc_level=0` manualmente o correggi i link interni.
- **Immagini mancanti**: verifica i percorsi relativi rispetto al file markdown o all’`image_root` globale.
- **PDF senza stile**: assicurati che `use_default_style` sia vero o fornisci un CSS. Esegui con `--css-file` per stampare il CSS applicato (aggiungi un print di debug nel codice se necessario).
- **Conversione si arresta**: esegui `python -m src.md_to_pdf` sui singoli file per isolare l’errore.

---

## 14. Sviluppo

### Test

```powershell
uv run pytest tests/           # esegue tutti i test
```

I test coprono le funzioni principali in `tests/test_md_to_pdf.py` e l’interfaccia CLI in `tests/test_main.py`.

### Linting e type checking

```powershell
ruff check .                  # lint
ruff check . --fix            # correzioni automatiche
ty check .                    # controllo tipi
```

Segui gli schemi esistenti quando aggiungi nuovo codice.

---

## 15. Contribuire e estendere

- Aggiungi nuove funzionalità in `src/md_to_pdf.py` o nel runner a seconda dei casi.
- Aggiorna o aggiungi test per ogni nuovo comportamento.
- Documenta le opzioni di configurazione o i nuovi flag CLI in questa guida e nella traduzione inglese.
- Usa gli script `backlog` (vedi `backlog/config.yml`) per la gestione delle attività, se mantieni il progetto.

---

## 16. Letture e analisi avanzate

La sezione precedente (nel documento inglese) contiene un’analisi ULTRATHINK che copre la gestione delle ancore, i limiti del CSS, la risoluzione delle immagini, la logica di ritento, le performance e la struttura dei file. Riferisciti a quella parte quando progetti modifiche importanti. Le priorità per miglioramenti futuri sono:

1. Conservazione delle ancore / segnalibri
2. Report di riepilogo ed accumulo errori
3. Concorrenza configurabile
4. Strumento di validazione CSS

---

## 17. Comandi di esempio

```powershell
# converti docs/ ricorsivamente con impostazioni predefinite
uv run _main.py

# conversione di un singolo file
tree docs | select-string "\.md$" | % { uv run _main.py $_.Line $("out/" + (Split-Path $_.Line -Leaf).Replace('.md','.pdf')) }

# usa un foglio di stile personalizzato
uv run _main.py docs out --css-file custom.css
```

---

## 18. Ottenere aiuto

Se hai bisogno di assistenza o vuoi che l’autore implementi una delle migliorie suggerite, apri un issue o una pull request nel repository. Indica quale dei punti prioritari vorresti affrontare (conservazione delle ancore, report di riepilogo, concorrenza, validatore CSS).

_Fine della guida utente._
