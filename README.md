# Indicatori Scopus per il CV

Ogni lunedì GitHub esegue `update_metrics.py` e aggiorna `metrics.tex`, che il CV su Overleaf legge da URL.

## Configurazione

1. Crea un repository **pubblico** e carica il contenuto di questa cartella, compreso
   `.github/workflows/update-metrics.yml`.
2. **Settings → Secrets and variables → Actions → New repository secret**:
   nome `SCOPUS_API_KEY`, valore la chiave creata su <https://dev.elsevier.com>.
   Non scrivere mai la chiave in un file del repository.
3. **Actions → Update Scopus metrics → Run workflow** e controlla che i valori in
   `metrics.tex` coincidano con il profilo Scopus.
4. Apri `metrics.tex` su GitHub, premi **Raw** e copia l'indirizzo.
5. Su Overleaf elimina `metrics.tex`, poi **New file → From external URL**: incolla
   l'indirizzo e chiama il file `metrics.tex`.

## Uso

Su Overleaf apri `metrics.tex`, premi **Refresh** e ricompila.

L'h-index di Google Scholar si aggiorna a mano, nel `metrics.tex` di questo repository.

## Se il workflow fallisce

Apri il log in **Actions**. I valori precedenti restano validi.

- `nessuna chiave`: il secret manca o ha un nome diverso da `SCOPUS_API_KEY`.
- `HTTP 401` o `403`: chiave errata, oppure Elsevier non accetta richieste da fuori ateneo.
- `HTTP 429`: quota esaurita, riprova più avanti.
