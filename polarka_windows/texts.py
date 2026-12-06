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
    "password_note": "Heslo chrání peněženku na tomto počítači; program ho chce při otevření a při každém odeslání. Nejméně 10 znaků. Soubor peněženky jde otevřít jen pod tímto účtem Windows na tomto počítači. Když heslo zapomenete, přeinstalujete Windows nebo přejdete na jiný počítač, peněženku obnovíte jen ze slov.",
    "passwords_differ": "Hesla se neshodují.",
    "password_short": "Heslo musí mít nejméně 10 znaků.",
    "continue": "Pokračovat",
    "back": "Zpět",
    "words_title": "Vaše obnovovací slova",
    "words_note": "Tato slova JSOU vaše peněženka. Napište si je na papír, v tomto pořadí, a schovejte ho. Kdo slova zná, může mince utratit. Když se počítač rozbije, peněženku obnovíte jen z nich; záloha složky programu nestačí. Nefoťte je, nekopírujte je a neukládejte do počítače.",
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
    "forgot": "Zapomněl(a) jsem heslo: obnovit ze slov",
    "forgot_confirm": "Stávající soubor peněženky program odloží do složky {folder} (nesmaže ho) a peněženku pak obnovíte ze slov. Obnovená peněženka nebude znát platby odeslané z původní; pokud nějaká čekala na potvrzení, neposílejte ji znovu a nejdřív se podívejte do pohybů. Pokračovat?",
    "wrong_password": "Heslo nesedí. Pokud jste přeinstalovali Windows, přenesli peněženku na jiný počítač nebo vám někdo nastavil nové heslo k Windows, tento soubor už otevřít nejde ani se správným heslem: obnovte peněženku ze slov.",
    "plain_wallet": "Tento soubor peněženky není zapečetěný heslem a program ho neotevře. Obnovte peněženku ze slov.",
    "working": "Pracuji…",
    "tab_wallet": "Peněženka",
    "tab_send": "Odeslat",
    "tab_mine": "Těžba",
    "tab_about": "O programu",
    "address": "Vaše adresa",
    "copy": "Kopírovat",
    "new_address": "Nová adresa pro příjem",
    "balance": "K dispozici",
    "unripe": "Zraje (odměny za vlastní bloky, 100 bloků)",
    "set_aside": "V odcházející platbě (celé mince i s vracenými drobnými)",
    "height": "Výška řetězce",
    "refresh": "Obnovit",
    "history": "Pohyby",
    "history_too_many": "Pohyby teď ukázat nejde: peněženka používá víc než 100 adres a server je neumí sečíst najednou. Zůstatek a odesílání fungují.",
    "updated": "Obnoveno {when}",
    "col_time": "Čas",
    "col_amount": "Částka NORTH",
    "col_conf": "Potvrzení",
    "col_kind": "Druh",
    "kind_reward": "odměna za blok",
    "kind_in": "příjem",
    "kind_out": "odeslání",
    "waiting": "čeká",
    "server_down": "Server peněženky teď neodpovídá. Mince jsou v pořádku, zkuste to za chvíli.",
    "local_error": "Soubor peněženky na tomto počítači nejde přečíst nebo zapsat ({why}). Zkontrolujte místo na disku a antivir.",
    "send_to": "Komu (adresa north1…)",
    "send_amount": "Kolik NORTH",
    "send_prepare": "Připravit platbu",
    "send_available": "K dispozici: {n} NORTH",
    "sending": "Odesílám platbu…",
    "confirm_title": "Potvrzení platby",
    "confirm_text": "Odeslat {sent} NORTH\nna adresu {to}\n\nPoplatek sítě: {fee} NORTH\nCelkem z peněženky: {total} NORTH\n\nPlatbu nejde vrátit. Pro potvrzení zadejte heslo.",
    "confirm_send": "Odeslat",
    "cancel": "Zrušit",
    "sent_ok": "Platba odeslána. Číslo transakce:\n{txid}",
    "sent_unknown": "Server platbu nepotvrdil ani neodmítl. Neposílejte ji znovu: program ji hlídá a za pár minut se ukáže v pohybech. Číslo transakce:\n{txid}",
    "sent_kept": "Server platbu odmítl, nic neodešlo ({note}). Mince zůstávají v peněžence.",
    "sent_other": "Platba je zapsaná, stav: {state}. {note}",
    "bad_address": "Tohle není adresa NORTH: {why}",
    "bad_amount": "Částka není v pořádku: pište číslice, desetinnou čárku nebo tečku, nejvýš 8 desetinných míst, bez mezer a bez oddělovačů tisíců.",
    "mine_note": "Těžba běží v programu IronMiner (open source, GPL) a posílá práci do poolu Polarka. Pool platí za každý podíl a každých 10 minut vyplácí na adresu peněženky, jakmile máte aspoň 1 NORTH. Poplatek poolu 5 %. Výplaty z poolu jsou běžné platby, nezrají.",
    "mine_threads": "Vlákna procesoru",
    "mine_start": "Spustit těžbu",
    "mine_stop": "Zastavit těžbu",
    "mine_rate": "Rychlost",
    "mine_shares": "Podíly přijaté / odmítnuté",
    "mine_pool": "V poolu",
    "pool_line": "podílů {shares}, vyděláno {earned}, vyplaceno {paid}, čeká {owed} NORTH",
    "mine_no_miner": "Program IronMiner chybí nebo nejde spustit ({path}). Antivir ho možná zablokoval, viz O programu.",
    "mine_ended": "IronMiner skončil sám (kód {code}). Možná ho zablokoval antivir; poslední řádky jsou níže.",
    "hint_large_pages": "Tip: s velkými stránkami paměti (Lock pages in memory) těží IronMiner o 10 až 20 % rychleji. Návod je v O programu.",
    "hint_no_pool": "Pool se nedaří spojit. Zkontrolujte připojení k internetu a bránu firewall.",
    "hint_port_busy": "Port 4048 už používá jiný program (jiný těžař?). Zavřete ho a spusťte těžbu znovu.",
    "about_text": (
        "Polarka pro Windows {version}\n\n"
        "Peněženka: klíče zůstávají jen na tomto počítači, zapečetěné vaším heslem a účtem Windows. "
        "Zůstatek a odesílání jdou přes veřejný server projektu Northbound ({server}). Server nevidí vaše klíče ani slova, "
        "vidí ale vaše adresy, zůstatek a platby.\n\n"
        "Těžba: IronMiner {miner} od Ironfista (GPL v2). Jeho licence a odkaz na zdrojový kód jsou ve složce ironminer vedle programu, podrobnosti v THIRD_PARTY.md.\n\n"
        "Antivir: Windows Defender a jiné antiviry často označí těžební program jako nežádoucí a zablokují ho. "
        "Když těžba nejde spustit, povolte v Zabezpečení Windows (Ochrana před viry a hrozbami, Historie ochrany) právě tuto zablokovanou položku, "
        "nebo přidejte do výjimek jen soubor ironminer\\cpuminer.exe ve složce programu. Celou složku do výjimek nedávejte.\n\n"
        "Velké stránky (jen Windows Pro a vyšší): secpol.msc, Místní zásady, Přiřazení uživatelských práv, Uzamknout stránky v paměti, přidat svůj účet, "
        "pak se odhlásit a přihlásit. Volitelné, těžba jde i bez toho.\n\n"
        "Data: {folder}"),
    "open_folder": "Otevřít složku s daty",
    "website": "polarka.org",
    "error": "Chyba",
    "close_mining": "Těžba běží. Zavřením programu se zastaví.",
    "close_sending": "Platba se právě odesílá. Opravdu zavřít? Program ji při příštím otevření dohledá.",
    "already_running": "Polarka už běží. Přepněte se do otevřeného okna.",
}

EN = {
    "title": "Polarka: TrueNorth (NORTH) wallet and mining",
    "welcome": "Welcome. This program makes a wallet for the TrueNorth coin (NORTH) and mines in the Polarka pool. Nothing is downloaded; the block chain stays on the servers.",
    "new_wallet": "Make a new wallet",
    "restore_wallet": "Restore a wallet from its words",
    "language": "Česky",
    "password": "Password",
    "password_again": "Password again",
    "password_note": "The password guards the wallet on this computer; the program asks for it when it opens the wallet and for every payment. At least 10 characters. The wallet file opens only under this Windows account on this computer. If you forget the password, reinstall Windows or move to another computer, only the words bring the wallet back.",
    "passwords_differ": "The passwords differ.",
    "password_short": "The password needs at least 10 characters.",
    "continue": "Continue",
    "back": "Back",
    "words_title": "Your recovery words",
    "words_note": "These words ARE your wallet. Write them on paper, in this order, and keep it safe. Whoever knows them can spend the coins. If this computer breaks, they alone bring the wallet back; a copy of the program's folder is not enough. Do not photograph them, copy them or keep them on a computer.",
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
    "forgot": "I forgot the password: restore from words",
    "forgot_confirm": "The program moves the present wallet file aside to {folder} (it does not delete it), and you then restore the wallet from its words. The restored wallet will not know the payments sent from the old one; if one was waiting for confirmation, do not send it again, look at the movements first. Go on?",
    "wrong_password": "The password does not fit. If you reinstalled Windows, moved the wallet to another computer or had your Windows password reset by someone else, this file cannot be opened even with the right password: restore the wallet from its words.",
    "plain_wallet": "This wallet file is not sealed with a password and the program does not open it. Restore the wallet from its words.",
    "working": "Working…",
    "tab_wallet": "Wallet",
    "tab_send": "Send",
    "tab_mine": "Mining",
    "tab_about": "About",
    "address": "Your address",
    "copy": "Copy",
    "new_address": "New receiving address",
    "balance": "Available",
    "unripe": "Maturing (rewards for own blocks, 100 blocks)",
    "set_aside": "In an outgoing payment (whole coins, change included)",
    "height": "Chain height",
    "refresh": "Refresh",
    "history": "Movements",
    "history_too_many": "Movements cannot be shown now: the wallet uses more than 100 addresses and the server cannot sum them up at once. Balance and sending work.",
    "updated": "Updated {when}",
    "col_time": "Time",
    "col_amount": "Amount NORTH",
    "col_conf": "Confirmations",
    "col_kind": "Kind",
    "kind_reward": "block reward",
    "kind_in": "received",
    "kind_out": "sent",
    "waiting": "waiting",
    "server_down": "The wallet server does not answer now. The coins are fine; try again in a while.",
    "local_error": "The wallet file on this computer cannot be read or written ({why}). Check the free disk space and the antivirus.",
    "send_to": "To (address north1…)",
    "send_amount": "How many NORTH",
    "send_prepare": "Prepare the payment",
    "send_available": "Available: {n} NORTH",
    "sending": "Sending the payment…",
    "confirm_title": "Confirm the payment",
    "confirm_text": "Send {sent} NORTH\nto {to}\n\nNetwork fee: {fee} NORTH\nTotal from the wallet: {total} NORTH\n\nA payment cannot be undone. Type the password to confirm.",
    "confirm_send": "Send",
    "cancel": "Cancel",
    "sent_ok": "Payment sent. Transaction id:\n{txid}",
    "sent_unknown": "The server neither confirmed nor refused the payment. Do not send it again: the program keeps watching it and it will show among the movements in a few minutes. Transaction id:\n{txid}",
    "sent_kept": "The server refused the payment, nothing left ({note}). The coins stay in the wallet.",
    "sent_other": "The payment is written down, state: {state}. {note}",
    "bad_address": "This is not a NORTH address: {why}",
    "bad_amount": "The amount is not right: type digits and a decimal point or comma, at most 8 decimals, with no spaces and no thousands separators.",
    "mine_note": "Mining runs in IronMiner (open source, GPL) and sends its work to the Polarka pool. The pool pays for every share and pays out to the wallet's address every 10 minutes once you have at least 1 NORTH. Pool fee 5 %. Payouts from the pool are ordinary payments; they do not mature.",
    "mine_threads": "CPU threads",
    "mine_start": "Start mining",
    "mine_stop": "Stop mining",
    "mine_rate": "Speed",
    "mine_shares": "Shares accepted / rejected",
    "mine_pool": "In the pool",
    "pool_line": "{shares} shares, earned {earned}, paid {paid}, owed {owed} NORTH",
    "mine_no_miner": "IronMiner is missing or cannot start ({path}). An antivirus may have blocked it, see About.",
    "mine_ended": "IronMiner ended by itself (code {code}). An antivirus may have blocked it; its last lines are below.",
    "hint_large_pages": "Tip: with large memory pages (Lock pages in memory) IronMiner mines 10 to 20 % faster. See About.",
    "hint_no_pool": "The pool cannot be reached. Check the internet connection and the firewall.",
    "hint_port_busy": "Port 4048 is already used by another program (another miner?). Close it and start mining again.",
    "about_text": (
        "Polarka for Windows {version}\n\n"
        "Wallet: the keys stay on this computer only, sealed with your password and your Windows account. "
        "Balance and payments go through the public server of the Northbound project ({server}). The server never sees your keys or words, "
        "but it does see your addresses, balance and payments.\n\n"
        "Mining: IronMiner {miner} by Ironfist (GPL v2). Its licence and where to get its source are in the ironminer folder beside the program; details in THIRD_PARTY.md.\n\n"
        "Antivirus: Windows Defender and other antivirus programs often flag mining programs as unwanted and block them. "
        "If mining does not start, allow just that blocked item in Windows Security (Virus & threat protection, Protection history), "
        "or exclude only the file ironminer\\cpuminer.exe in the program's folder. Do not exclude the whole folder.\n\n"
        "Large pages (Windows Pro and above only): secpol.msc, Local Policies, User Rights Assignment, Lock pages in memory, add your account, "
        "then sign out and in again. Optional; mining works without it.\n\n"
        "Data: {folder}"),
    "open_folder": "Open the data folder",
    "website": "polarka.org",
    "error": "Error",
    "close_mining": "Mining is running. Closing the program stops it.",
    "close_sending": "A payment is being sent right now. Close anyway? The program will look it up when it opens again.",
    "already_running": "Polarka is already running. Switch to the open window.",
}

LANGS = {"cs": CS, "en": EN}

# what a wallet refusal means, in the user's words; anything else is shown as the wallet said it
REFUSALS = {
    "cs": {
        "NOT_ENOUGH": "V peněžence není dost mincí, které jdou teď utratit.",
        "NOTHING_TO_SPEND": "V peněžence zatím nejsou mince, které jde utratit. Odměny za vlastní bloky zrají 100 bloků (asi 3 hodiny 20 minut).",
        "AMOUNT_TOO_SMALL": "Částka je příliš malá.",
        "AMOUNT": "Částka není v pořádku.",
        "ADDRESS": "Tohle není adresa NORTH.",
        "OVER_LIMIT": "Poplatek se mezitím změnil. Připravte platbu znovu.",
        "ALREADY": "Tahle platba už byla odeslána.",
        "OPEN_PAYMENT": "Předchozí platba zůstala nevyřízená a server neukazuje žádnou z jejích mincí. Program proto nic dalšího neposílá, aby nemohly projít obě. Zkuste to později; když to trvá déle než den, napište nám (polarka.org).",
        "TOO_MANY_OPEN": "Peněženka už rozdala 20 adres, na které nic nepřišlo. Použijte některou z nich.",
        "TOO_MANY_ADDRESSES": "Peněženka používá víc adres, než program prohlíží. Použijte dříve vydanou adresu.",
        "JOURNAL": "Deník plateb v peněžence nejde přečíst; program proto nic neposílá. Napište nám (polarka.org).",
        "LOCKED": "S peněženkou pracuje jiný program nebo jiné okno Polarky. Zavřete ho a zkuste to znovu.",
        "SEALED": "Soubor peněženky je poškozený nebo pochází z jiného programu. Obnovte peněženku ze slov.",
        "PASSWORD": "Heslo nesedí.",
    },
    "en": {
        "NOT_ENOUGH": "The wallet does not hold enough coins that can be spent now.",
        "NOTHING_TO_SPEND": "The wallet holds no coins that can be spent yet. Rewards for own blocks mature for 100 blocks (about 3 hours 20 minutes).",
        "AMOUNT_TOO_SMALL": "The amount is too small.",
        "AMOUNT": "The amount is not right.",
        "ADDRESS": "This is not a NORTH address.",
        "OVER_LIMIT": "The fee changed in the meantime. Prepare the payment again.",
        "ALREADY": "This payment was sent already.",
        "OPEN_PAYMENT": "An earlier payment is still open and the server shows none of its coins. So the program sends nothing more, so that both cannot arrive. Try again later; if it lasts longer than a day, write to us (polarka.org).",
        "TOO_MANY_OPEN": "The wallet has handed out 20 addresses that nothing came to. Use one of them.",
        "TOO_MANY_ADDRESSES": "The wallet uses more addresses than the program looks at. Use an address handed out before.",
        "JOURNAL": "The wallet's payment journal cannot be read, so the program pays nothing. Write to us (polarka.org).",
        "LOCKED": "Another program or another Polarka window works with the wallet. Close it and try again.",
        "SEALED": "The wallet file is damaged or comes from another program. Restore the wallet from its words.",
        "PASSWORD": "The password does not fit.",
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
