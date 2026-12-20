# TradeLog — connecteur MT5 local (lecture seule)

## Sécurité et périmètre

- Le serveur écoute exclusivement sur \`127.0.0.1:8765\` (ordinateur local).
- Utilise l'intégration Python officielle MetaTrader 5 pour communiquer avec le terminal MT5 local.
- Lit uniquement l'état du terminal et l'historique des deals.
- N'appelle aucune fonction d'envoi/modification/suppression d'ordre (\`order_send\`, etc.).
- N'installe aucun EA, ne crée aucun ordre et ne modifie aucun SL/TP.
- Ne stocke aucun mot de passe MT5. Le numéro de compte et le serveur associés à chaque compte TradeLog sont conservés localement dans le navigateur.
- Ne change jamais de compte MT5 : il lit uniquement le compte déjà ouvert dans le terminal.
- Le jeton d'accès est généré une fois et conservé sur ce PC (%APPDATA%\\TradeLog). Ne le partage jamais.

**Important :** MT5 reste connecté au serveur du courtier. Le connecteur ne communique pas directement avec le serveur du courtier, mais lit les informations accessibles au terminal. Lecture seule ne signifie donc pas absence de connexion au compte.

## Prérequis

- Windows 10/11
- MetaTrader 5 installé, ouvert et connecté au compte
- Python 3.10+ (64 bits recommandé)

## Utilisation simplifiée (décembre 2026)

1. **Première fois :** double-clic sur `install.bat` (installe les composants Python), puis sur `start.bat`.
   TradeLog s'ouvre et se relie tout seul au connecteur (le jeton est retenu sur ce PC).
2. Dans TradeLog → Outils & intégrations → Synchronisation MT5 : choisis le compte TradeLog et clique
   « Associer le compte MT5 actuellement ouvert » (une seule fois par compte).
3. **Démarrage avec Windows (recommandé) :** double-clic sur `activer-demarrage-auto.bat`.
   Le connecteur se lance en arrière-plan à chaque ouverture de session, sans fenêtre.
   Pour arrêter : `desactiver-demarrage-auto.bat`.
4. Ensuite, à chaque ouverture de TradeLog sur ce PC (MT5 ouvert), les nouveaux trades clôturés du compte
   ouvert dans MT5 sont importés automatiquement. Bouton « Synchroniser maintenant » pour le faire à la demande.

Sécurité (compte de challenge) :
- lecture seule : aucun ordre, aucune modification de SL/TP, aucun robot de trading ;
- le connecteur ne change **jamais** de compte MT5 et ne lance jamais MT5 lui-même : il lit uniquement le compte déjà ouvert ;
- il n'écoute que sur 127.0.0.1 (ce PC) et n'accepte que les pages TradeLog ;
- mise à jour automatique gratuite depuis GitHub à chaque démarrage (`mise-a-jour.ps1`).

Anti-doublons : une position MT5 déjà importée n'est jamais réimportée ; un trade saisi à la main est reconnu
(compte, jour ±1, symbole, sens, PNL ou volume) et complété au lieu d'être dupliqué ; en cas de doute, rien
n'est importé automatiquement et la position est proposée dans « Lire l'historique MT5 ».

## Installation

1. Décompresser le dossier.
2. Double-cliquer sur \`install.bat\`.
3. Ouvrir MT5 et vérifier que le compte est connecté. Les comptes supplémentaires pourront être ajoutés plus tard dans MT5, avec leurs identifiants enregistrés dans le terminal.
4. Double-cliquer sur \`start.bat\`.
5. Garder la fenêtre ouverte pendant la synchronisation.

Le connecteur affiche un jeton temporaire à chaque lancement. La future interface TradeLog l'utilisera pour demander les données depuis ce même PC.

## Endpoints locaux

Tous les appels nécessitent l'en-tête \`Authorization: Bearer <jeton>\`.

- \`GET http://127.0.0.1:8765/health\`
- \`GET http://127.0.0.1:8765/status\`
- \`GET http://127.0.0.1:8765/history?days=90\` (1 à 365 jours)

Le navigateur n'accepte les requêtes cross-origin que depuis les origines explicitement autorisées dans \`connector.py\`. Le serveur n'écoute pas sur le réseau local.

## Limites actuelles

Cette première brique est le pont local. Elle ne modifie pas TradeLog ni Supabase et ne réalise aucun import. L'étape suivante consiste à intégrer l'interface de prévisualisation et le rapprochement manuel des deals avec les trades saisis dans TradeLog. Aucun rapprochement ne doit reposer uniquement sur la date, puisque le journal ne conserve pas l'heure d'ouverture.


## Dépôts et retraits

La route `/history` expose également les mouvements MT5 de type `DEAL_TYPE_BALANCE` (type numérique 2). Un montant positif est proposé comme dépôt ; un montant négatif comme retrait. Les crédits, bonus, frais, commissions et corrections ne sont pas automatiquement classés comme dépôts/retraits.

Dans TradeLog, ces mouvements apparaissent dans l'aperçu de synchronisation. L'utilisateur doit confirmer l'import. Le ticket MT5 est conservé dans la note du mouvement (`MT5 ticket #...`) pour éviter de réimporter le même mouvement lors d'une synchronisation ultérieure. Aucun mouvement n'est écrit avant confirmation.
