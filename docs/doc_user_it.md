
# Markdown → PDF — Guida utente

Questo documento spiega come usare il convertitore Markdown→PDF presente in questo
repository, sia da riga di comando sia come libreria Python. Le istruzioni sono allineate
al comportamento reale del codice (vedi `src/md_to_pdf.py` e `_main.py`).

Destinatari: autori che generano PDF da Markdown, team CI e sviluppatori che integrano la
conversione in workflow Python.

Prerequisiti

- Python 3.13+ (ambiente virtuale consigliato)
- `uv` per eseguire i comandi del progetto

Panoramica rapida

- Runner: `_main.py` — legge `config.toml`, risolve le opzioni e converte una cartella
  di Markdown in PDF preservando la struttura delle cartelle.
- Libreria: `src/md_to_pdf.py` — espone `convert_md_file` e `convert_directory`.
- Configurazione: `config.toml` con valori predefiniti; gli argomenti CLI sovrascrivono il TOML.

## Installazione e avvio rapidi

Creare e attivare l'ambiente virtuale e installare il pacchetto in modalità sviluppo:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
uv install
uv run pip install -e .
```

Eseguire il runner del progetto (converte `settings.md_folder_path` → `settings.pdf_folder_path`):

```powershell
uv run _main.py
```

Visualizzare le opzioni:

```powershell
uv run _main.py --help
```

## Configurazione

Il file principale è `config.toml`. Chiavi comuni lette da `_main.py`:

- `md_folder_path` — directory sorgente dei file Markdown
- `pdf_folder_path` — directory destinazione dei PDF generati
- `[conversion]` — impostazioni predefinite della conversione (`ConversionConfig`)

Esempio minimo `config.toml`:

```toml
version = "0.1"
md_folder_path = "docs"
pdf_folder_path = "build/pdf"

[conversion]
recursive = true
toc_level = 2
optimize = true
use_default_style = true
```

Mappatura nomi e flag (importante)

- Campo TOML: `use_default_style` (in `ConversionConfig`).
- Parametro API: `use_default_css` (in `convert_md_file`).
- Flag CLI: `--no-default-style` (nega lo stile predefinito).

Nota: `_main.py` effettua la mappatura `use_default_style` → `use_default_css` quando
costruisce le opzioni di runtime. In caso di problemi con gli stili, verificare TOML,
flag CLI e chiamate API.

## Opzioni CLI più usate

- `-n`, `--non-recursive` — non scansionare sottocartelle
- `--toc-level N` — profondità della TOC (0 disabilita)
- `--no-optimize` — disabilita l'ottimizzazione PDF
- `--css-file PATH` — aggiunge il contenuto di un CSS al CSS predefinito
- `--no-default-style` — non caricare il CSS predefinito
- `--accessible` — usare lo stylesheet accessibile (`src/styles/accessible.css`)
- `--image-root PATH` — directory base per risolvere immagini relative

Esempio: convertire `docs/` in `out/` senza ricorsione e senza stile predefinito:

```powershell
uv run _main.py docs out --non-recursive --no-default-style
```

## API programmatica (esempi)

```python
from pathlib import Path
from src.md_to_pdf import convert_md_file, convert_directory

convert_md_file(Path('docs/guide.md'), output_path=Path('build/guide.pdf'), toc_level=2)
convert_directory(Path('docs'), recursive=True)
```

Parametri importanti: `toc_level`, `optimize`, `user_css` (stringa), `use_default_css`,
`accessible`, `image_root`.

## CSS e stile

- Stili inclusi: `src/styles/default.css` e `src/styles/accessible.css`.
- Estendere lo stile: usare `--css-file` (CLI) o `user_css` (API).
- Sostituire lo stile incluso: usare `--no-default-style`.
- Nota: il renderer PDF supporta un sottoinsieme di CSS; evitare selettori complessi e
  funzionalità specifiche del browser.

## Ancore, link e TOC — comportamento

- I link interni come `[testo](#ancora)` vengono rimossi prima del rendering per
  prevenire errori quando il renderer non trova la destinazione.
- Se il renderer segnala "No destination with id", il convertitore riprova con
  `toc_level=0` per consentire il completamento della conversione.

Questa scelta favorisce l'affidabilità nella conversione batch a scapito di alcuni link interni.

## Immagini

- I percorsi relativi vengono risolti rispetto alla cartella del file Markdown per
  impostazione predefinita.
- Per un comportamento globale sui percorsi delle immagini, usare `--image-root`.

## Errori e ritentativi

- Errore recuperabile: "No destination with id" → retry automatico con TOC disabilitato.
- Altri errori vengono loggati; `_main.py` prosegue con i file successivi.

## Prestazioni

- Il rendering è monothread; per grandi batch valutare parallelizzazione o streaming.

## Risoluzione rapida problemi

- Immagini mancanti: verificare i percorsi relativi o impostare `--image-root`.
- PDF senza stile: controllare `use_default_style` o fornire un CSS valido.
- "No destination with id": convertire il file singolarmente con `toc_level=0`.

## Sviluppo e verifiche

- Test: `uv run pytest tests/`
- Lint: `ruff check .` e `ruff check . --fix`
