# Hospital Planner

Aplikace pro paralelní plánování služeb lékařů v malé nemocnici.

**Autor:** Tomáš Bakalík  
**Škola:** SPŠE Ječná  
**Jazyk:** Python 3.10+  
**Verze:** 1.0

## Stažení a spuštění aplikace

[Stáhnout hotovou aplikaci pro Windows](https://github.com/TomasBakalik/bakalik_mala_nemocnice/releases/latest)

1. Stáhněte soubor `HospitalPlanner-v1.0-windows.zip`.
2. Rozbalte celý ZIP archiv.
3. Otevřete složku `HospitalPlanner`.
4. Spusťte soubor `HospitalPlanner.exe`.

Instalace Pythonu ani vývojového prostředí není nutná.

Pro správnou funkčnost aplikace je nutné zachovat všechny soubory a složky rozbalené aplikace. Aplikaci umístěte do složky, ve které máte oprávnění zapisovat soubory.

## Hlavní funkce

- Generování platných rozpisů nemocničních služeb.
- Paralelní zpracování pomocí samostatných procesů.
- Nastavitelný počet výpočetních procesů.
- Pozastavení, obnovení a restart výpočtu.
- Zobrazení aktuálního stavu výpočetních procesů.
- Kontrola dostupnosti a kvalifikací lékařů.
- Detekce nedostatečné personální kapacity.
- Analýza vytíženosti lékařů.
- Vyhodnocení preferovaných směn.
- Porovnávání nalezených rozpisů.
- Automatické ukládání výsledků a logů.
- Konzolové uživatelské rozhraní v češtině.

## Režimy výpočtu

| Režim | Popis |
| --- | --- |
| ALL | Vyhledání všech platných rozpisů. |
| LIMIT | Vyhledání maximálně zadaného počtu rozpisů. |
| TIMEOUT | Vyhledávání po stanovenou dobu. |

Výpočet může skončit dříve, pokud byly vyčerpány všechny možnosti.

Počet ukládaných rozpisů lze nastavit nezávisle na počtu nalezených rozpisů. Hodnota 0 znamená ukládání všech výsledků.

## Pravidla plánování

Aplikace podporuje:

- Denní a noční dvanáctihodinové směny.
- Individuální dostupnost lékařů.
- Dovolené a časová omezení.
- Minimální a maximální počet směn.
- Týdenní limity směn.
- Maximální počet pracovních dní za sebou.
- Zakázané přechody mezi směnami.
- Požadované kvalifikace lékařů.
- Povinnou a zakázanou spolupráci lékařů.
- Odlišné personální obsazení o víkendech.
- Preference denních a nočních směn.

Povinná pravidla musí splňovat každý nalezený rozpis. Preference jsou využívány při následném vyhodnocení výsledků.

## Konfigurace nemocnice

Konfigurační soubory jsou uložené ve složce `config/` ve formátu JSON.

Při spuštění aplikace se zobrazí seznam dostupných konfigurací včetně počtu lékařů, dní, pravidel a popisu konfigurace.

| Soubor | Účel |
| --- | --- |
| 00_vlastni_nemocnice.json | Konfigurace určená pro vlastní úpravy. |
| 01_jednoduche_planovani.json | Základní ukázka plánování. |
| 02_dostupnost_lekaru.json | Dostupnost lékařů a individuální omezení. |
| 03_kvalifikace_a_vztahy.json | Kvalifikace a spolupráce lékařů. |
| 04_mesicni_planovani.json | Plánování služeb na čtyři týdny. |
| 05_nedostatek_personalu.json | Ukázka neřešitelné konfigurace. |
| 06_zatezovy_test.json | Test paralelního zpracování a ovládání. |
| 07_preference_lekaru.json | Vyhodnocení preferovaných směn. |

### Příklad konfigurace

```json
{
  "start_date": "2027-01-04",
  "days": 2,
  "doctors": [
    {"id": "adam", "name": "Adam"},
    {"id": "barbora", "name": "Barbora"}
  ],
  "staffing": {
    "day": {"required_doctors": 1},
    "night": {"required_doctors": 1}
  },
  "rules": [
    {"type": "max_shifts_per_day", "max": 1}
  ]
}
```

Tato konfigurace představuje nemocnici se dvěma lékaři a plánovacím obdobím dvou dní.

Na každé směně je vyžadován jeden lékař. Každý lékař může odpracovat maximálně jednu směnu za den.

Výsledkem jsou čtyři platné rozpisy.

### Podporované typy pravidel

| Typ pravidla | Význam |
| --- | --- |
| max_shifts_per_day | Maximální počet směn za den. |
| unavailable | Nedostupnost lékařů. |
| forbidden_transition | Zakázaný přechod mezi směnami následujících dní. |
| forbidden_pair | Zákaz společné směny dvou lékařů. |
| required_companion | Požadavek na přítomnost alespoň jednoho určeného kolegy. |
| shift_count | Minimální nebo maximální počet směn za období či týden. |
| max_consecutive_days | Maximální počet pracovních dní za sebou. |

Pro vytvoření vlastní nemocnice lze upravit soubor
`00_vlastni_nemocnice.json` nebo vytvořit nový konfigurační soubor.

## Ovládání aplikace

1. Vyberte konfigurační soubor.
2. Zadejte počet výpočetních procesů.
3. Vyberte režim výpočtu.
4. Nastavte případný početní nebo časový limit.
5. Nastavte maximální počet ukládaných rozpisů.
6. Spusťte výpočet prostřednictvím hlavního menu.

### Hlavní menu

| Volba | Funkce |
| --- | --- |
| 1 | Spustit výpočet |
| 2 | Zobrazit stav výpočtu |
| 3 | Pozastavit výpočet |
| 4 | Obnovit výpočet |
| 5 | Restartovat výpočet |
| 6 | Ukončit aplikaci |
| 7 | Zobrazit nalezený rozpis |
| 8 | Změnit konfiguraci |
| 9 | Zobrazit aktuální konfiguraci |
| 10 | Porovnat dva rozpisy |

Během výpočtu zůstává hlavní menu dostupné. Uživatel může sledovat stav výpočtu, zobrazovat uložené výsledky a řídit pracovní procesy.

Po úpravě konfiguračního souboru je potřeba konfiguraci znovu načíst pomocí volby 8.

## Princip výpočtu

Pro generování rozpisů je použit algoritmus backtracking.

Algoritmus postupně vytváří kombinace lékařů pro jednotlivé směny a kontroluje jejich platnost podle nastavených pravidel.

Pokud kombinace nesplňuje některé povinné pravidlo, algoritmus danou větev dále neprohledává.

Výpočet je rozdělen na samostatné části, které zpracovávají jednotlivé pracovní procesy.

Pro řízení procesů, sdílení počtu výsledků a synchronizaci zápisu jsou využívány nástroje modulu multiprocessing.

## Funkce navíc

### Porovnávání rozpisů

Aplikace umožňuje porovnat dva uložené rozpisy a zobrazit:

- Změny v obsazení jednotlivých směn.
- Počet změněných směn.
- Rozdíly v počtu odpracovaných směn.
- Rozdíly v pracovních hodinách.
- Rovnoměrnost vytíženosti lékařů.
- Splnění preferencí.

Uživatel tak může posoudit, který z nalezených rozpisů lépe odpovídá jeho požadavkům.

### Analýza vytíženosti

U každého lékaře je evidován počet denních a nočních směn, celkový počet směn, pracovní hodiny a splnění preferencí.

Aplikace také zobrazuje rozdíl mezi nejvíce a nejméně vytíženým lékařem.

### Kontrola personální kapacity

Před zahájením generování aplikace kontroluje dostupnost lékařů, požadované kvalifikace a základní denní personální kapacitu.

Tato kontrola umožňuje včas odhalit některé neřešitelné konfigurace a zabránit zbytečnému výpočtu.

Úspěšná kontrola nezaručuje existenci platného rozpisu.

## Ukládání výsledků

Výsledky jsou ukládány do automaticky vytvořené složky `results/`.

Každý výpočet má vlastní soubor ve formátu JSONL, kde každý řádek představuje jeden nalezený a uložený rozpis.

Součástí výsledků je obsazení směn a statistika vytíženosti jednotlivých lékařů.

## Logování

Aplikace automaticky vytváří složku `logs/`.

Hlavní proces a jednotlivé pracovní procesy mají vlastní logovací soubory.

Zaznamenávají se zejména:

- Zahájení a ukončení výpočtu.
- Identifikátory pracovních procesů.
- Průběh zpracování.
- Počty nalezených rozpisů.
- Pozastavení a obnovení výpočtu.
- Důvody ukončení výpočtu.
- Případné chyby.

Logy umožňují zpětně analyzovat průběh výpočtu.

## Struktura projektu

| Soubor nebo složka | Účel |
| --- | --- |
| main.py | Konzolové uživatelské rozhraní. |
| windows_launcher.py | Spouštění samostatné Windows aplikace. |
| src/models.py | Datové modely lékařů a směn. |
| src/configuration.py | Načítání konfigurace. |
| src/validation.py | Validace konfigurace. |
| src/generator.py | Generování rozpisů. |
| src/rules.py | Kontrola pravidel plánování. |
| src/parallel.py | Řízení paralelního výpočtu. |
| src/worker.py | Pracovní procesy. |
| src/precheck.py | Kontrola personální kapacity. |
| src/results.py | Ukládání a zobrazování výsledků. |
| src/comparison.py | Porovnávání rozpisů. |
| src/diagnostics.py | Logování průběhu výpočtu. |
| config/ | Konfigurační soubory nemocnice. |
| test/ | Automatické testy. |
| bin/ | Skript pro sestavení Windows aplikace. |
| logs/ | Automaticky vytvářené logy. |
| results/ | Automaticky vytvářené výsledky. |

## Použité technologie

- Python
- Multiprocessing
- Threading
- Backtracking
- JSON a JSONL
- Unittest
- PyInstaller
- Git a GitHub

## Spuštění ze zdrojového kódu

Pro spuštění ze zdrojového kódu je vyžadován Python 3.10 nebo novější.

Stažení projektu:

```bash
git clone https://github.com/TomasBakalik/bakalik_mala_nemocnice.git
cd bakalik_mala_nemocnice
```

Windows:

```powershell
python main.py
```

macOS a Linux:

```bash
python3 main.py
```

Aplikace pro svůj běžný provoz nevyžaduje externí Python knihovny.

## Sestavení Windows aplikace

Pro vytvoření samostatně spustitelné aplikace je využíván PyInstaller.

Instalace PyInstalleru:

```powershell
python -m pip install pyinstaller
```

Sestavení aplikace:

```powershell
.\bin\build_windows.bat
```

Výsledná aplikace se nachází ve složce `dist/HospitalPlanner/`.

## Automatické testy

Projekt obsahuje 48 automatických testů, které byly úspěšně spuštěny na Windows.

Testy ověřují:

- Načítání a validaci konfigurací.
- Generování platných rozpisů.
- Dodržování pravidel plánování.
- Paralelní zpracování a řízení výpočtu.
- Početní a časové limity.
- Ukládání výsledků a logů.
- Kontrolu personální kapacity.
- Analýzu vytíženosti.
- Porovnávání rozpisů.

Spuštění testů na Windows:

```powershell
python -m unittest discover -s test -v
```

Spuštění testů na macOS a Linuxu:

```bash
python3 -m unittest discover -s test -v
```

## Omezení aplikace

Počet možných rozpisů výrazně narůstá s počtem lékařů a délkou plánovaného období.

Pro rozsáhlé konfigurace je proto doporučeno využívat početní nebo časový limit a omezit počet ukládaných výsledků.

Aplikace vyhodnocuje preference lékařů a rovnoměrnost vytíženosti, ale automaticky nevyhledává optimální rozpis.

Aplikace vznikla jako školní projekt a používá modelová pravidla nemocničního plánování.

## Vývoj projektu

Projekt byl vytvářen postupně s využitím verzovacího systému Git.

Při vývoji byla využita umělá inteligence jako pomocný nástroj pro návrh řešení, konzultace, tvorbu a úpravy zdrojového kódu a testování.