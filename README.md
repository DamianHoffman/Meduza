<p align="center">
  <a href="docs/meduza-demo.mp4">
    <img src="docs/meduza-demo.gif" width="760" alt="Film: klient pyta Meduzę o zwrot i zamówienie, a ona odpowiada i czyta odpowiedź na głos">
  </a>
</p>
<p align="center"><sub>Kliknij, żeby obejrzeć film w pełnej jakości (MP4, 30 sekund)</sub></p>

<h1 align="center"><img src="assets/logo.png" width="52" align="absmiddle" alt=""> Meduza</h1>

<p align="center">
  <b>Asystent obsługi klienta dla sklepów internetowych.</b><br>
  Odpowiada na pytania, sprawdza zamówienia, przyjmuje zwroty i czyta odpowiedzi na głos.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licencja-MIT-6F6BC4.svg" alt="Licencja MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB.svg" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Go-1.21%2B-00ADD8.svg" alt="Go 1.21+">
</p>

## W skrócie

Meduza to czat, który wstawiasz na stronę swojego sklepu. Klient pisze pytanie, a ona odpowiada na podstawie Twoich zasad: wysyłki, zwrotów, FAQ. Potrafi też sprawdzić zamówienie albo założyć zwrot, a odpowiedź może przeczytać na głos.

<img src="docs/img/kroki.png" alt="Trzy kroki: klient pisze na czacie, Meduza zna zasady sklepu i sprawdza zamówienia, odpowiedź przychodzi w kilka sekund, także na głos">

Kod jest otwarty (licencja MIT). Demo działa po polsku, w fikcyjnym sklepie Aurora Wnętrza. W swoim sklepie zmieniasz nazwę, dokumenty i ustawienia bota.

## Co potrafi

<img src="docs/img/mozliwosci.png" alt="Sześć kart: odpowiada z dokumentów, mówi Twoim tonem, wykonuje zadania, czyta na głos, nie zgaduje, otwarty kod">

## Jak to wygląda w sklepie

<img src="docs/img/sklep.png" alt="Strona sklepu z małym przyciskiem Meduzy w prawym dolnym rogu">

<img src="docs/img/ekrany.png" alt="Trzy rozmowy: pytanie o zasady zwrotów, status zamówienia, zwrot z potwierdzeniem">

<sub>Interfejs na zrzutach jest prawdziwy. Odpowiedzi bota są przykładowe (wpisane skryptem), bo zrzuty powstały bez klucza API.</sub>

## Nie zgaduje

Najgorszy chatbot to taki, który pewnie podaje nieprawdę. Gdy odpowiedzi nie ma w Twoich dokumentach, Meduza mówi to wprost i proponuje rozmowę z człowiekiem. Zasada siedzi w pliku konfiguracyjnym, więc możesz ją zmienić.

<img src="docs/img/nie-zgaduje.png" alt="Porównanie: chatbot wymyśla godziny sklepu w Berlinie, Meduza przyznaje, że nie wie, i proponuje kontakt z zespołem">

## Jak to działa pod spodem

<img src="docs/img/architektura.png" alt="Schemat: klient, aplikacja w Pythonie, dokumenty sklepu, Claude API, funkcje, usługa głosowa w Go i ElevenLabs">

Aplikacja w Pythonie prowadzi rozmowę z Claude i podaje mu zasady sklepu oraz listę funkcji. Jeśli Claude potrzebuje sprawdzić zamówienie, prosi o funkcję, a aplikacja ją wykonuje. Głos to osobna, malutka usługa w Go.

## Z czego jest zrobiony

<img src="docs/img/technologie.png" alt="Python, Go, Claude API, ElevenLabs, HTML CSS JS">

## Co ten projekt pokazuje

<img src="docs/img/co-pokazuje.png" alt="Funkcje wywoływane przez model, dwa języki i dwa procesy, prawie bez zależności, testy na prawdziwych atakach">

Gdzie to zobaczyć w kodzie:

- [`services/claude_service.py`](services/claude_service.py): pętla, w której model wywołuje funkcje (z limitem prób i obsługą błędów)
- [`voice-service/main.go`](voice-service/main.go): usługa głosowa w Go, tylko na bibliotece standardowej
- [`app.py`](app.py): serwer HTTP w czystym Pythonie, z ochroną przed wyjściem poza katalog `assets/` i z limitami czasu
- [`tests/`](tests) i [`voice-service/main_test.go`](voice-service/main_test.go): 35 testów, działają bez kluczy i bez internetu

<img src="docs/img/testy.png" alt="Wynik testów: 26 testów w Pythonie i 9 w Go, wszystkie przechodzą">

## Uruchom u siebie

<img src="docs/img/uruchomienie.png" alt="Cztery kroki: pobierz ZIP, weź klucz API, wklej polecenie asystentowi AI, gotowe">

<details>
<summary><b>Nie jestem programistą</b></summary>

<br>

1. Na tej stronie kliknij zielony przycisk **Code**, potem **Download ZIP**. Rozpakuj plik.
2. Załóż konto na [console.anthropic.com](https://console.anthropic.com) i weź klucz API (wymagany). Klucz z [elevenlabs.io](https://elevenlabs.io) jest potrzebny tylko, jeśli chcesz głos.
3. Otwórz rozpakowany folder w asystencie AI, który umie czytać pliki i uruchamiać polecenia, np. [Claude Code](https://claude.com/claude-code), i wklej to:

```
Chcę uruchomić chatbota Meduza (projekt w tym folderze) w moim sklepie
internetowym. Proszę:

1. Sprawdź, czy mam Pythona 3.10+ i Go 1.21+, a jeśli nie, pomóż mi je
   zainstalować.
2. Zainstaluj zależności i utwórz pliki .env na podstawie plików
   .env.example.
3. Poproś mnie o klucz API Anthropic (wymagany) i klucz ElevenLabs
   (opcjonalny, tylko dla głosu). Jeśli nie mam kluczy, powiedz, gdzie
   je zdobyć.
4. Zapytaj mnie o mój sklep: nazwę, co sprzedaje, zasady wysyłki i
   zwrotów oraz jakim tonem ma mówić asystent. Na tej podstawie
   zaktualizuj bot_config.py i pliki w knowledge_base/.
5. Uruchom wszystko i otwórz czat w przeglądarce, żebym mógł go
   wypróbować.

Tłumacz każdy krok prostym językiem i pytaj mnie o zgodę, zanim
cokolwiek uruchomisz lub zmienisz.
```

Asystent zrobi resztę i dopyta o to, czego mu brakuje.

</details>

<details>
<summary><b>Jestem programistą</b></summary>

<br>

Potrzebujesz Pythona 3.10+ oraz Go 1.21+, jeśli chcesz głos.

```bash
git clone https://github.com/DamianHoffman/meduza.git
cd meduza

# aplikacja
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # wpisz ANTHROPIC_API_KEY
python app.py                 # http://localhost:5000

# głos (opcjonalnie, w drugim terminalu)
cd voice-service
cp .env.example .env          # wpisz ELEVENLABS_API_KEY
go run .
```

Bez kluczy aplikacja też wstaje: odpowiada wtedy oznaczonym komunikatem demo, więc interfejs można obejrzeć od razu.

Testy:

```bash
python -m unittest -v
cd voice-service && go test ./...
```

</details>

## Ustawienia pod Twój sklep

- [`bot_config.py`](bot_config.py): nazwa sklepu i asystenta, ton wypowiedzi, reguły
- [`knowledge_base/`](knowledge_base): zasady sklepu jako zwykłe pliki `.md`, wczytują się same
- [`templates/index.html`](templates/index.html): wygląd i teksty strony oraz okna czatu
- [`services/tools.py`](services/tools.py): zadania bota. Status zamówienia, zwrot i umówienie terminu działają na przykładowych danych, podepnij tu swoje systemy

## Zanim uruchomisz to na żywo

To projekt demonstracyjny, nie gotowy produkt.

- **Weryfikacja klienta.** Funkcje sprawdzające zamówienia i zwroty działają na samym numerze zamówienia. Zanim podłączysz prawdziwe dane, dodaj sprawdzanie, że pyta właściciel zamówienia (np. dopasowanie e-maila). Szczegóły w komentarzu na górze [`services/tools.py`](services/tools.py).
- **Brak logowania.** Każdy, kto trafi na adres aplikacji, może pisać z botem na Twój koszt. Nie wystawiaj jej publicznie bez uwierzytelniania i limitów.
- **Serwery deweloperskie.** Python i Go działają na prostych serwerach bez TLS. Przed wdrożeniem postaw przed nimi porządny reverse proxy.

## Licencja

MIT, szczegóły w pliku [LICENSE](LICENSE).
