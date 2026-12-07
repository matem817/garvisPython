import re
import sys
import json
import pdfplumber

COLONNE = ["ora", "docente_assente", "classe", "docente_sostituente", "titolo"]
EREDITABILI = COLONNE[1:]


def leggi_variazioni(percorso_pdf: str) -> dict:
    """
    Legge il PDF delle variazioni d'orario e restituisce un dict
    {numero_riga: {ora, docente_assente, classe, docente_sostituente, titolo}}.

    Nella tabella le celle sono unite: una cella None significa "stesso valore
    della riga sopra" (es. più sostituti per la stessa classe, o più docenti
    assenti con la stessa classe e lo stesso sostituto), mentre una
    cella '' è davvero vuota. Le righe separatrici (prima cella '' e resto None)
    segnano il cambio di ora; il numero dell'ora è letto dalla prima cella
    oppure, se manca (come per l'ultima ora), è quello precedente + 1.
    """
    righe = {}
    n = 0
    ora = None            # ora corrente, es. "1^ ora"
    num_ora = 0
    ultimo = {c: None for c in EREDITABILI}
    nuovo_gruppo = True

    with pdfplumber.open(percorso_pdf) as pdf:
        for pagina in pdf.pages:
            for tabella in pagina.extract_tables():
                for riga in tabella:
                    if riga[0] == "Ora":                       # intestazione
                        continue
                    if riga[0] == "" and all(c is None for c in riga[1:]):
                        nuovo_gruppo = True                    # separatore di ora
                        continue

                    if riga[0]:                                # etichetta esplicita
                        m = re.match(r"(\d+)", riga[0])
                        num_ora = int(m.group(1)) if m else num_ora + 1
                        ora = riga[0]
                        nuovo_gruppo = False
                    elif nuovo_gruppo:                         # ora senza etichetta
                        num_ora += 1
                        ora = f"{num_ora}^ ora"
                        nuovo_gruppo = False

                    valori = dict(zip(COLONNE, riga))
                    # None = cella unita con quella sopra -> eredita, colonna per colonna
                    # ('' = cella davvero vuota, resta vuota)
                    for chiave in EREDITABILI:
                        if valori[chiave] is None:
                            valori[chiave] = ultimo[chiave]
                        else:
                            ultimo[chiave] = valori[chiave]
                    n += 1
                    righe[n] = {
                        "ora": ora,
                        "docente_assente": valori["docente_assente"] or None,
                        "classe": valori["classe"] or None,
                        "docente_sostituente": valori["docente_sostituente"] or None,
                        "titolo": valori["titolo"] or None,
                    }
    return righe


if __name__ == "__main__":
    percorso = sys.argv[1] if len(sys.argv) > 1 else "file0.pdf"
    risultato = leggi_variazioni(percorso)
    print(json.dumps(risultato, ensure_ascii=False, indent=2))
