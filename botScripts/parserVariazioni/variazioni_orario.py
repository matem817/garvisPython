import logging
import re
import threading
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from io import BytesIO
from random import randint

from botScripts.parserVariazioni.classevivaAPI import Session
import pdfplumber

logger = logging.getLogger(__name__)

MESI = {"gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5,
        "giugno": 6, "luglio": 7, "agosto": 8, "settembre": 9, "ottobre": 10,
        "novembre": 11, "dicembre": 12}


def leggi_data(pdf) -> datetime:
    """Estrae il giorno delle variazioni dall'intestazione della prima pagina."""
    testo = pdf.pages[0].extract_text() or ""
    m = re.search(r"(\d{1,2})\s+(" + "|".join(MESI) + r")\s+(\d{4})", testo, re.I)
    if not m:
        raise ValueError("Data non trovata nel PDF")
    return datetime(int(m.group(3)), MESI[m.group(2).lower()], int(m.group(1)))

COLONNE = ["ora", "docente_assente", "classe", "docente_sostituente", "titolo"]
EREDITABILI = COLONNE[1:]

@dataclass
class Variazioni:
    var_date: datetime
    data: dict

def leggi_variazioni(byte_stream_pdf: BytesIO) -> Variazioni:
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

    with pdfplumber.open(byte_stream_pdf) as pdf:
        data_var = leggi_data(pdf)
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
                        "ora": (ora or "")[:1],
                        "docente_assente": valori["docente_assente"] or None,
                        "classe": (valori["classe"] or "").replace("^", "") or None,
                        "docente_sostituente": valori["docente_sostituente"] or None,
                        "titolo": valori["titolo"] or None,
                    }
    return Variazioni(var_date=data_var, data=righe)

class ManageVariazioni:
    def __init__(self, classeviva_session: Session):
        self._loaded: list[Variazioni]=[]
        self._session= classeviva_session
        self._stop_updating= threading.Event()
        self._oldvar=[]
        self._thread=None

    def start(self):
        self._stop_updating.clear()
        self._thread = threading.Thread(target=self.fetching_thread, daemon=True)
        self._thread.start()
        return self._thread

    def stop(self):
        self._stop_updating.set()
        if self._thread:
            self._thread.join()

    def clean_loaded(self):
        threshold_date = date.today() - timedelta(days=2)
        self._loaded = [i for i in self._loaded if i.var_date.date() >= threshold_date]

    def fetch_variazioni(self):
        yesterday = date.today() - timedelta(days=1)
        logging.debug(yesterday)
        bacheca = self._session.get_bacheca()
        variazioni_orario = []
        for i in bacheca["items"]:
            if "variazioni orario" in i["cntTitle"].lower():
                if datetime.fromisoformat(i["pubDT"]).date() < yesterday:
                    break
                    #classeviva restituisce in orine cronologico, se troviamo una data minore a ieri tutte
                    #quelle dopo saranno antecedenti al nostro filtro
                    #su questa condizione si basa tutta la logica quindi spero sia vera e che classeviva
                    #non si giri male e cambi tutto
                variazioni_orario.append(i)

        if self._oldvar == variazioni_orario:
            return
        logging.info("Found new variazioni")
        self._oldvar=variazioni_orario
        for i in variazioni_orario:
            file=self._session.get_attachment(i["pubId"], 1)
            varObj = leggi_variazioni(BytesIO(file))
            self.load_file(varObj)


    def fetching_thread(self):
        logging.info("Schedule changes fetchin thread started")
        while not self._stop_updating.is_set():
            self.fetch_variazioni()
            if self._stop_updating.wait(900 + randint(0, 100)):
                logging.info("schedule changes fetchin thread stopped")
                break

    def load_file(self, variazioni: Variazioni):
        self._loaded.append(variazioni)
        self.clean_loaded()

    def get_var_for_class(self, day: date, _class: str):
        data: Variazioni.data = None
        for i in self._loaded:
            if i.var_date.date() == day:
                data = i.data
                break
        if not data:
            return None
        class_var = []
        for k, v in data.items():
            if v["classe"]==_class.upper():
                class_var.append(v)
        return class_var

def pretty_print(variazioni) -> str:
    message=f"Variazioni d'orario:\n"
    last_hour=""
    for i in variazioni:
        if last_hour != i["ora"]:
            message += f"{i["ora"]} Ora: ({i['titolo']})\n"
        message+=(f"    Manca:{i["docente_assente"]}\n"
                  f"    Sostituisce:{i["docente_sostituente"]}\n")
        last_hour=i["ora"]
    return message

