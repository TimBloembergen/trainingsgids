# Trainingsgids: werkafspraken

Persoonlijke trainingsapp (PWA) voor één gebruiker, vooral op een iPhone vanaf het beginscherm. Live via GitHub Pages vanaf `main`.
Hoe alles technisch werkt staat in `README.md`; de oefenvideo's staan in `tools/blender/README.md`. Lees het deel dat je nodig hebt voordat je iets verandert.

**Deze repository is openbaar.** Zet er nooit de sheet-link, web-app-link, sync-code, koppelcode, e-mailadressen of gezondheidsgegevens in, ook niet in commits, pull requests of testdata. Vraag ook niet om de code in de chat te plakken.

## Samenwerken

- Antwoord in het Nederlands, kort en in gewone taal. Geef bij een keuze één advies.
- Een vraag of losse opmerking is geen opdracht. Leg uit wat je zou doen en bouw pas na een duidelijke ja. Een gevraagde wijziging of gemelde fout mag je wel meteen uitwerken op een branch.
- Werk op een branch en laat het resultaat zien met een schermafbeelding.
- Zeg pas dat iets "in de app staat" als het gemerged is en de Pages-publicatie gelukt is. Noem dan het versienummer (onderaan Instellingen; `tg-build` in `index.html`).
- Zeg eerlijk wat niet getest is. Een echte iPhone kun je meestal niet testen.
- Vermijd handwerk voor de gebruiker, zoals een nieuwe `Code.gs` installeren of een iPhone-opdracht aanpassen. Kan het niet anders, zeg dat dan vóór je begint.

## Mergen: alleen met toestemming

- Je mag zelf een pull request maken en mergen naar `main`, maar pas nadat de gebruiker daar duidelijk ja op heeft gezegd. Mergen zet de wijziging meteen live.
- Vraag het als laatste zin van je bericht, bijvoorbeeld: "Zal ik er een pull request voor maken en die mergen?"
- Een ja geldt alleen voor de wijziging die je net hebt laten zien. Komt er daarna iets bij, laat dat zien en vraag het opnieuw.
- Geen antwoord, een andere vraag of een nieuwe opdracht is geen toestemming. Push nooit rechtstreeks naar `main`.
- Controleer na het mergen of de Pages-publicatie gelukt is en meld dat.

## Ontwerp

- Neon is het standaardthema (`src/neon.css`). Licht en donker moeten ook goed blijven.
- De app opent op de weekpagina, behalve als er een training of wandeling loopt.
- Geen uitleg boven pagina's en geen invulveld voor iets dat vaststaat. Het stappendoel is altijd 10.000.
- Gewicht hoort bij Metingen en Voortgang, niet op de weekpagina.
- Toon stappen per dag; gemiddelden staan apart op Voortgang.
- Het menu onderaan is een zwevende balk in iOS-stijl. De balken bovenaan mogen niet verschuiven bij het scrollen.

## Bouwen

- Pas `index.html` nooit met de hand aan. Wijzig `src/` of `tools/` en draai `python3 tools/build.py`. Commit `index.html` mee, zonder de map `debug/`.
- Verander je `tools/apps-script/Code.gs`, verhoog dan `SCRIPT_VERSION`. De gebruiker moet het script daarna zelf op een computer bijwerken, dus doe dit alleen als het echt nodig is.
- Een vervangen oefening houdt haar id (de rij in de sheet) en krijgt `since="JJJJ-MM-DD"` in `tools/training.py`.

## Controleren

- Bekijk wijzigingen op 390 en 320 pixels breed, in Neon, licht en donker: geen horizontale overloop en geen fouten in de console.
- Test ook zonder gegevens, zonder internet en met een nagebootste sheet. Schrijf nooit testgegevens naar de echte sheet.
- Kijk bij oefenvideo's naar de hele beweging: geen dumbbells of ledematen door het lichaam, geen knik in de onderarm, geen vreemde romp. Draai `check` en bekijk ook zelf de beelden.

## Valkuilen

- **Stappen:** iPhone en Apple Watch tellen dezelfde stappen. De opdracht op de iPhone gebruikt daarom alleen het horloge als bron.
- **Gezondheid** is niet leesbaar als de iPhone vergrendeld is. De opdracht start daarom bij het openen van een app, niet op een tijdstip.
- **Updates:** iOS bewaart de beginpagina een tijdje. Zie `checkUpdate` en `refreshStartPage` in `src/template.html`.
- **Oefeningen:** geen dumbbell tussen de voeten.

## Plannen (nog niet begonnen, eerst overleggen)

- De app met Capacitor inpakken als iPhone-app, voor eigen gebruik.
- Daarna stappen, gewicht en trainingen rechtstreeks via Apple Gezondheid, zodat de iPhone-opdrachten weg kunnen.
- Voeding, taille en het weekoverzicht in de app zelf. De Google Sheet blijft de reservekopie tot de iPhone-app dat overneemt.
- Een vervanger voor de decline sit-ups op Dag 2. Voorstel: leg curl op de rug met een handdoek onder de hielen.
