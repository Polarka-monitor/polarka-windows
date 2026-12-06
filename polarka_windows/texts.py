"""The program's texts in Czech and English."""

import locale
import os

CS = {
    "title": "Polarka: peněženka a těžba TrueNorth (NORTH)",
    "welcome": "Vítejte. Program vytvoří peněženku pro minci TrueNorth (NORTH) a umí těžit v poolu Polarka. Nic se nestahuje, celý blockchain zůstává na serverech.",
    "new_wallet": "Vytvořit novou peněženku",
    "restore_wallet": "Obnovit peněženku ze slov",
    "language": "English",
    "password": "Heslo",
    "password_again": "Heslo znovu",
    "password_note": "Heslo chrání peněženku na tomto počítači a program ho chce při otevření a při každém odeslání. Nejméně 8 znaků. Když heslo zapomenete, peněženku obnovíte jen ze slov.",
    "passwords_differ": "Hesla se neshodují.",
    "password_short": "Heslo musí mít nejméně 8 znaků.",
    "continue": "Pokračovat",
    "back": "Zpět",
    "words_title": "Vaše obnovovací slova",
    "words_note": "Tato slova JSOU vaše peněženka. Napište si je na papír, v tomto pořadí, a schovejte ho. Kdo slova zná, může mince utratit. Když se počítač rozbije, peněženku obnovíte jen z nich. Nefoťte je a neukládejte do počítače.",
    "words_written": "Slova mám napsaná na papíře",
    "verify_title": "Kontrola slov",
    "verify_note": "Napište slova číslo {a} a {b}, ať víme, že je máte správně.",
    "word_n": "Slovo č. {n}",
    "verify_wrong": "Slova nesouhlasí. Zkontrolujte papír.",
    "restore_title": "Obnova ze slov",
    "restore_note": "Napište obnovovací slova oddělená mezerou (12 nebo 24 slov).",
    "words_bad": "Slova nejsou v pořádku: {why}",
    "unlock_title": "Otevřít peněženku",
    "unlock": "Otevřít",
    "wrong_password": "Špatné heslo.",
    "working": "Pracuji…",
    "tab_wallet": "Peněženka",
    "tab_send": "Odeslat",
    "tab_mine": "Těžba",
    "tab_about": "O programu",
    "address": "Vaše adresa",
    "copy": "Kopírovat",
    "copied": "Zkopírováno",
    "new_address": "Nová adresa pro příjem",
    "balance": "K dispozici",
    "unripe": "Zraje (odměny z těžby, 100 bloků)",
    "set_aside": "Čeká na potvrzení",
    "height": "Výška řetězce",
    "refresh": "Obnovit",
    "history": "Pohyby",
    "col_time": "Čas",
    "col_amount": "Částka NORTH",
    "col_conf": "Potvrzení",
    "col_kind": "Druh",
    "kind_reward": "odměna za blok",
    "kind_in": "příjem",
    "kind_out": "odeslání",
    "waiting": "čeká",
    "server_down": "Server peněženky teď neodpovídá. Mince jsou v pořádku, zkuste to za chvíli.",
    "send_to": "Komu (adresa north1…)",
    "send_amount": "Kolik NORTH",
    "send_prepare": "Připravit platbu",
    "send_available": "K dispozici: {n} NORTH",
    "confirm_title": "Potvrzení platby",
    "confirm_text": "Odeslat {sent} NORTH\nna adresu {to}\n\nPoplatek sítě: {fee} NORTH\nCelkem z peněženky: {total} NORTH\n\nPlatbu nejde vrátit. Pro potvrzení zadejte heslo.",
    "confirm_send": "Odeslat",
    "cancel": "Zrušit",
    "sent_ok": "Platba odeslána. Číslo transakce:\n{txid}",
    "sent_state": "Platba je zapsaná, stav: {state}. {note}",
    "bad_address": "Tohle není adresa NORTH: {why}",
    "bad_amount": "Částka není v pořádku.",
    "mine_note": "Těžba běží v programu IronMiner (open source, GPL) a posílá práci do poolu Polarka. Pool platí za každý podíl, výplata každých 10 minut od 1 NORTH na vaši adresu. Poplatek poolu 5 %.",
    "mine_threads": "Vlákna procesoru",
    "mine_start": "Spustit těžbu",
    "mine_stop": "Zastavit těžbu",
    "mine_rate": "Rychlost",
    "mine_shares": "Podíly přijaté / odmítnuté",
    "mine_pool": "V poolu",
    "pool_line": "podílů {shares}, vyděláno {earned}, vyplaceno {paid}, čeká {owed} NORTH",
    "mine_no_miner": "Program IronMiner chybí ve složce programu ({path}). Antivir ho možná odstranil, viz O programu.",
    "hint_large_pages": "Tip: s velkými stránkami paměti (Lock pages in memory) těží IronMiner o 10 až 20 % rychleji. Návod je v O programu.",
    "hint_no_pool": "Pool se nedaří spojit. Zkontrolujte připojení k internetu a bránu firewall.",
    "about_text": (
        "Polarka pro Windows {version}\n\n"
        "Peněženka: klíče zůstávají jen na tomto počítači, zapečetěné vaším heslem a účtem Windows. "
        "Zůstatek a odesílání jdou přes veřejný server projektu Northbound ({server}). Server nevidí vaše klíče.\n\n"
        "Těžba: IronMiner {miner} od Ironfista (GPL v2), zdrojový kód viz THIRD_PARTY.md ve složce programu.\n\n"
        "Antivir: Windows Defender a jiné antiviry často označí těžební program jako nežádoucí a zablokují ho. "
        "Když těžba nejde spustit, přidejte složku programu do výjimek (Zabezpečení Windows, Ochrana před viry a hrozbami, Vyloučení).\n\n"
        "Velké stránky: secpol.msc, Místní zásady, Přiřazení uživatelských práv, Uzamknout stránky v paměti, přidat svůj účet, "
        "pak se odhlásit a přihlásit. Volitelné, těžba jde i bez toho.\n\n"
        "Data: {folder}"),
    "open_folder": "Otevřít složku s daty",
    "website": "polarka.org",
    "error": "Chyba",
    "close_mining": "Těžba běží. Zavřením programu se zastaví.",
}

EN = {
    "title": "Polarka: TrueNorth (NORTH) wallet and mining",
    "welcome": "Welcome. This program makes a wallet for the TrueNorth coin (NORTH) and mines in the Polarka pool. Nothing is downloaded; the block chain stays on the servers.",
    "new_wallet": "Make a new wallet",
    "restore_wallet": "Restore a wallet from its words",
    "language": "Česky",
    "password": "Password",
    "password_again": "Password again",
    "password_note": "The password guards the wallet on this computer; the program asks for it when it opens the wallet and for every payment. At least 8 characters. If you forget it, only the words bring the wallet back.",
    "passwords_differ": "The passwords differ.",
    "password_short": "The password needs at least 8 characters.",
    "continue": "Continue",
    "back": "Back",
    "words_title": "Your recovery words",
    "words_note": "These words ARE your wallet. Write them on paper, in this order, and keep it safe. Whoever knows them can spend the coins. If this computer breaks, they alone bring the wallet back. Do not photograph them or keep them on a computer.",
    "words_written": "I have written the words on paper",
    "verify_title": "Checking the words",
    "verify_note": "Type words number {a} and {b}, to make sure you have them right.",
    "word_n": "Word {n}",
    "verify_wrong": "The words do not match. Check the paper.",
    "restore_title": "Restore from words",
    "restore_note": "Type the recovery words separated by spaces (12 or 24 words).",
    "words_bad": "The words are not right: {why}",
    "unlock_title": "Open the wallet",
    "unlock": "Open",
    "wrong_password": "Wrong password.",
    "working": "Working…",
    "tab_wallet": "Wallet",
    "tab_send": "Send",
    "tab_mine": "Mining",
    "tab_about": "About",
    "address": "Your address",
    "copy": "Copy",
    "copied": "Copied",
    "new_address": "New receiving address",
    "balance": "Available",
    "unripe": "Maturing (mining rewards, 100 blocks)",
    "set_aside": "Waiting for confirmation",
    "height": "Chain height",
    "refresh": "Refresh",
    "history": "Movements",
    "col_time": "Time",
    "col_amount": "Amount NORTH",
    "col_conf": "Confirmations",
    "col_kind": "Kind",
    "kind_reward": "block reward",
    "kind_in": "received",
    "kind_out": "sent",
    "waiting": "waiting",
    "server_down": "The wallet server does not answer now. The coins are fine; try again in a while.",
    "send_to": "To (address north1…)",
    "send_amount": "How many NORTH",
    "send_prepare": "Prepare the payment",
    "send_available": "Available: {n} NORTH",
    "confirm_title": "Confirm the payment",
    "confirm_text": "Send {sent} NORTH\nto {to}\n\nNetwork fee: {fee} NORTH\nTotal from the wallet: {total} NORTH\n\nA payment cannot be undone. Type the password to confirm.",
    "confirm_send": "Send",
    "cancel": "Cancel",
    "sent_ok": "Payment sent. Transaction id:\n{txid}",
    "sent_state": "The payment is written down, state: {state}. {note}",
    "bad_address": "This is not a NORTH address: {why}",
    "bad_amount": "The amount is not right.",
    "mine_note": "Mining runs in IronMiner (open source, GPL) and sends its work to the Polarka pool. The pool pays for every share, every 10 minutes from 1 NORTH, to your address. Pool fee 5 %.",
    "mine_threads": "CPU threads",
    "mine_start": "Start mining",
    "mine_stop": "Stop mining",
    "mine_rate": "Speed",
    "mine_shares": "Shares accepted / rejected",
    "mine_pool": "In the pool",
    "pool_line": "{shares} shares, earned {earned}, paid {paid}, owed {owed} NORTH",
    "mine_no_miner": "IronMiner is missing from the program's folder ({path}). An antivirus may have removed it, see About.",
    "hint_large_pages": "Tip: with large memory pages (Lock pages in memory) IronMiner mines 10 to 20 % faster. See About.",
    "hint_no_pool": "The pool cannot be reached. Check the internet connection and the firewall.",
    "about_text": (
        "Polarka for Windows {version}\n\n"
        "Wallet: the keys stay on this computer only, sealed with your password and your Windows account. "
        "Balance and payments go through the public server of the Northbound project ({server}). The server never sees your keys.\n\n"
        "Mining: IronMiner {miner} by Ironfist (GPL v2); for its source see THIRD_PARTY.md in the program's folder.\n\n"
        "Antivirus: Windows Defender and other antivirus programs often flag mining programs as unwanted and block them. "
        "If mining does not start, add the program's folder to the exclusions (Windows Security, Virus & threat protection, Exclusions).\n\n"
        "Large pages: secpol.msc, Local Policies, User Rights Assignment, Lock pages in memory, add your account, "
        "then sign out and in again. Optional; mining works without it.\n\n"
        "Data: {folder}"),
    "open_folder": "Open the data folder",
    "website": "polarka.org",
    "error": "Error",
    "close_mining": "Mining is running. Closing the program stops it.",
}

LANGS = {"cs": CS, "en": EN}

# what a wallet refusal means, in the user's words; anything else is shown as the wallet said it
REFUSALS = {
    "cs": {
        "NOT_ENOUGH": "V peněžence není dost mincí, které jdou teď utratit.",
        "NOTHING_TO_SPEND": "V peněžence zatím není nic, co jde utratit. Odměny z těžby zrají 100 bloků (asi 3 hodiny 20 minut).",
        "AMOUNT_TOO_SMALL": "Částka je příliš malá.",
        "OPEN_PAYMENT": "Předchozí platba ještě není vyřízená. Počkejte pár minut a zkuste to znovu.",
        "PASSWORD": "Špatné heslo.",
    },
    "en": {
        "NOT_ENOUGH": "The wallet does not hold enough coins that can be spent now.",
        "NOTHING_TO_SPEND": "The wallet holds nothing that can be spent yet. Mining rewards mature for 100 blocks (about 3 hours 20 minutes).",
        "AMOUNT_TOO_SMALL": "The amount is too small.",
        "OPEN_PAYMENT": "The previous payment is not settled yet. Wait a few minutes and try again.",
        "PASSWORD": "Wrong password.",
    },
}


def default_lang():
    for name in ("LANG", "LC_ALL"):
        v = os.environ.get(name, "")
        if v.lower().startswith("cs"):
            return "cs"
    try:
        loc = locale.getlocale()[0] or ""
    except ValueError:
        loc = ""
    return "cs" if loc.lower().startswith(("cs", "czech")) else "en"


class Texts:
    def __init__(self, lang=None):
        self.lang = lang if lang in LANGS else default_lang()

    def __call__(self, key, **kw):
        text = LANGS[self.lang].get(key) or EN[key]
        return text.format(**kw) if kw else text

    def refusal(self, kind, message):
        return REFUSALS[self.lang].get(kind, message)
