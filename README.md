PROJEKT ZALICZENIOWY: TWORZENIE USLUG SIECIOWYCH REST
Nieoczywisty Przewodnik i Rezerwacja Doświadczeń (Hidden Gems & Event Booking)

SPIS TRESCI:
1. Opis Architektury
2. Diagram Klas (Struktura Bazodanowa)
3. Opis Endpointow REST API
4. Instrukcja Uruchomienia Systemu
5. Dane Kont Testowych


1. OPIS ARCHITEKTURY

Projekt laczy ze soba dwie koncepcje: aplikacje przewodnika turystycznego po unikalnych, cichych miejscach (tzw. "Hidden Gems") oraz restowy system rezerwacji, umozliwiajacy zakup biletow lub rezerwacje dostepu do tych miejsc po stalej cenie.

Aplikacja opiera sie na architekturze warstwowej z wyraznym rozdzieleniem czesci serwerowej od prezentacji:
- Front-end (Interfejs): Strona Single Page Application zbudowana w plikach static/index.html oraz static/app.js. Korzysta z darmowych map Leaflet i OpenStreetMap. Komunikuje sie z serwerem wylacznie przez zapytania sieciowe fetch do REST API.
- Back-end (Serwer): Napisany w Pythonie przy uzyciu frameworka FastAPI. Obsluguje walidacje, autoryzacje JWT, zabezpieczenia przed XSS i commercial-spam oraz serwuje dane.
- DTO (Dane): Pydantic definiuje schematy walidacji wejsciowej i wyjsciowej w pliku schemas.py.
- Baza danych: Relacyjna baza SQLite zintegrowana przez ORM SQLAlchemy (pliki database.py oraz models.py).


2. DIAGRAM KLAS (STRUKTURA BAZODANOWA)

Baza danych sklada sie z trzech glownych tabel powiazanych relacjami:

Tabela: Uzytkownik (User)
- id: Liczba (Klucz glowny)
- username: Tekst (Unikalny login)
- email: Tekst (Unikalny e-mail)
- hashed_password: Tekst (Zaszyfrowane haslo)
- role: Tekst (Rola: 'user' lub 'admin')

Tabela: Miejsce / Wydarzenie (Auction)
- id: Liczba (Klucz glowny)
- title: Tekst (Nazwa miejsca/wydarzenia)
- description: Tekst (Opis autentycznosci)
- category: Tekst (Kategoria nastroju)
- starting_price: Liczba zmiennoprzecinkowa (Cena biletu / wstepu)
- start_date: Data i czas (Rozpoczecie)
- end_date: Data i czas (Zakonczenie)
- owner_id: Liczba (Klucz obcy powiazany z User)
- latitude: Liczba zmiennoprzecinkowa (Szerokosc geograficzna)
- longitude: Liczba zmiennoprzecinkowa (Dlugosc geograficzna)
- image_filename: Tekst (Nazwa pliku zdjecia)
- crowd_status: Tekst (Tlok: Pusto, Normalnie, Tloczno)
- verification_status: Tekst (Status: pending, approved, rejected, requires_verification)
- last_updated: Data i czas (Ostatnia modyfikacja)

Tabela: Rezerwacja (Bid)
- id: Liczba (Klucz glowny)
- auction_id: Liczba (Klucz obcy powiazany z Auction)
- bidder_id: Liczba (Klucz obcy powiazany z User)
- amount: Liczba zmiennoprzecinkowa (Kwota rezerwacji w PLN)
- timestamp: Data i czas (Data dokonania rezerwacji)

Zwiazki:
- Jeden Uzytkownik moze dodac wiele Miejsc/Wydarzen.
- Jeden Uzytkownik moze dokonac wiele Rezerwacji.
- Jedno Miejsce/Wydarzenie moze posiadac wiele Rezerwacji.


3. OPIS ENDPOINTOW REST API

Kompletna, automatyczna dokumentacja techniczna w formacie OpenAPI (Swagger UI) generuje sie pod adresem /docs.

Uwierzytelnianie i Rejestracja:
- POST /register - Rejestracja nowego uzytkownika.
- POST /token - Logowanie uzytkownika, zwraca token JWT.

Zarzadzanie Uzytkownikami (REST 3.1):
- GET /users - Lista uzytkownikow (wymaga zalogowania).
- POST /users - Utworzenie uzytkownika (wymaga roli admina).
- GET /users/{id} - Szczegoly uzytkownika (wymaga zalogowania).
- PUT /users/{id} - Edycja danych profilu (dostepne dla wlasciciela konta lub admina).
- DELETE /users/{id} - Usuniecie konta (dostepne dla wlasciciela konta lub admina).

Zarzadzanie Miejscami i Wydarzeniami (REST 3.2):
- POST /auctions - Dodanie nowego unikalnego miejsca/wydarzenia (formularz z obsluga przesylania zdjecia JPG/PNG do 2MB).
- GET /auctions - Pobranie listy zatwierdzonych i aktywnych miejsc (filtrowanie po kategorii lub statusie).
- GET /auctions/{id} - Pobranie szczegolowych danych o danym miejscu wraz z lista rezerwacji.
- PUT /auctions/{id} - Edycja miejsca (dostepne dla wlasciciela lub admina).
- DELETE /auctions/{id} - Usuniecie miejsca (dostepne dla wlasciciela lub admina).

Rezerwacja (REST 3.3):
- POST /auctions/{id}/bids - Dokonanie rezerwacji (zakup biletu). System weryfikuje czy kwota odpowiada cenie oraz czy wydarzenie nie dobieglo konca.

Ochrona tlumu i Moderacja:
- POST /auctions/{id}/report-crowd - Zgloszenie poziomu zatloczenia miejsca (Pusto, Normalnie, Tloczno).
- GET /admin/auctions - Pelna lista miejsc dla moderatora (wymaga roli admina).
- POST /admin/auctions/{id}/moderate - Zatwierdzenie lub odrzucenie zgloszenia miejsca (wymaga roli admina).
- GET /admin/auctions/aging - Wyszukanie i oznaczanie miejsc nieaktualizowanych od 6 miesiecy (wymaga roli admina).


4. INSTRUKCJA URUCHOMIENIA SYSTEMU

Wymagania systemowe:
Zainstalowany interpreter Python w wersji 3.8 lub nowszej.

Kroki uruchomienia:

Krok 1: Instalacja zaleznosci
Otworz terminal w folderze projektu i wpisz:
pip3 install -r requirements.txt

Krok 2: Uruchomienie aplikacji
Wpisz w terminalu polecenie startowe uvicorn:
python3 -m uvicorn main:app --reload

Krok 3: Otwarcie w przegladarce
- Aplikacja webowa: http://127.0.0.1:8000
- Dokumentacja Swagger: http://127.0.0.1:8000/docs

Krok 4: Uruchomienie testow jednostkowych
Wpisz w terminalu:
pytest test_main.py


5. DANE KONT TESTOWYCH

Konta administratorów (rola admin):
- Login: artem | Haslo: artem123
- Login: nikita | Haslo: nikita123
- Login: illia | Haslo: illia123
- Login: admin | Haslo: password

Konta zwyklych uzytkownikow (rola user):
- Login: user | Haslo: password
- Login: tourist | Haslo: tourist123
- Login: jan_kowalski | Haslo: jan123
