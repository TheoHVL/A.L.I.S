# Notes de la phase 3 : streaming SSE et gestion des erreurs du front (17/12/2026)

## 1. PR 6 : la route `/chat/stream` (Théo, approuvée le 6/12)

### Que corrige le commit e31adb9 ?
Il corrige deux scénarios dans `event_flow` (`backend/app/main.py`) :

1. **Ollama coupe en pleine réponse.** Avant, httpx levait `RemoteProtocolError` (« peer closed connection without sending complete message body »). Cette exception n'était pas attrapée : `except (ConnectionError, httpx.ConnectError)` ne la couvre pas, car `RemoteProtocolError` n'est pas une sous-classe de `ConnectError`. Elle sortait donc du générateur alors que la réponse 200 était déjà partie. Le flux SSE s'arrêtait net, sans événement `erreur` ni `fin`, et le front ne savait pas pourquoi. Le correctif ajoute `except httpx.TransportError`, dont `RemoteProtocolError` est une sous-classe. Le front reçoit maintenant `{"type": "erreur", "message": "La connexion avec le modèle a été interrompue"}`. L'historique reste inchangé, car les `history.append` sont après la boucle et ne sont jamais atteints (le test `test_stream_connection_lost_after_first_token` le vérifie).
2. **Le Stop.** `aclosing` ferme tout de suite le générateur `stream_ollama` quand on sort de la boucle par le `return` sur `request.is_disconnected()` (voir plus bas). Le test `test_stop_leaves_history_unchanged_and_closes_ollama_stream` vérifie que le flux Ollama est bien fermé et que l'historique ne bouge pas.

### Pourquoi `except httpx.ConnectError` doit-il être placé avant `except httpx.TransportError` ?
`ConnectError` est une sous-classe de `TransportError`. Python teste les blocs `except` de haut en bas et exécute le premier qui correspond. Il faut donc mettre le plus précis en haut et le plus général en bas. Si `except httpx.TransportError` était en premier, il intercepterait aussi l'exception `ConnectError` : le bloc `ConnectError` ne serait jamais atteint, et un Ollama éteint afficherait « connexion interrompue » au lieu de « Le modèle local est indisponible ».

### À quoi sert `aclosing` autour de `stream_ollama` ?
Quand on quitte une boucle `async for` avant la fin, le générateur asynchrone n'est pas fermé. Il reste en suspens jusqu'au passage du garbage collector. Chez nous, cette sortie anticipée vient surtout du `return` exécuté quand `request.is_disconnected()` est vrai, c'est-à-dire quand l'utilisateur clique sur Stop (les exceptions aussi, mais c'est le cas secondaire).

Tant que `stream_ollama` n'est pas fermé, la requête HTTP en streaming vers Ollama reste ouverte. Ollama continue donc de générer des tokens sur le GPU pour une réponse que personne ne lira. `async with aclosing(...)` appelle `aclose()` dès qu'on sort du bloc, quelle que soit la raison (`return`, exception ou fin normale). Le générateur se termine (ses `finally` s'exécutent), la connexion vers Ollama se ferme, et Ollama arrête la génération.

## 2. PR 6 : vérifier que les tests protègent vraiment le code

### Pourquoi casser le code en changeant un mot plutôt qu'en le commentant ?
Python n'a pas d'étape de compilation qui « bloque » le code : le but est même l'inverse. Le code cassé doit rester valide et s'exécuter. Seule sa logique doit être fausse, par exemple `return` remplacé par `continue`, un autre message d'erreur, ou `TransportError` remplacé par `ConnectError`. Si le test devient rouge, cela prouve qu'il vérifie bien cette logique.

Si on commente la seule ligne d'un bloc (par exemple le corps d'un `if` ou d'un `except`), le bloc devient vide. Python lève alors une `IndentationError: expected an indented block` dès l'import de `app.main`, et tous les tests échouent. Un test rouge à cause de cette erreur ne prouve rien : il échouerait de la même façon même s'il ne vérifiait rien du tout.

### Qu'est-ce qu'une question de test discriminante, et pourquoi doit-elle le rester après plusieurs essais ?
C'est une question dont le résultat est différent selon que le code marche ou non. Pour le Stop, il faut une question qui produit une réponse longue : la génération doit encore tourner au moment du clic. Si le GPU retombe alors à 0 %, c'est bien grâce au Stop. Avec une question à réponse courte, la génération se termine d'elle-même avant le clic : le GPU retombe aussi, que le Stop marche ou pas, donc le test ne prouve rien.

Elle peut cesser de discriminer au fil des essais. Le modèle n'est pas déterministe, et l'historique (gardé en mémoire tant que le backend tourne) s'allonge avec les essais réussis. Le modèle peut alors répondre plus court (« comme je te l'ai dit… »), et on retombe dans le cas de la réponse courte. Il faut donc vérifier à chaque essai que la réponse est encore en cours au moment du Stop, et repartir d'un historique vide (redémarrer le backend) si besoin.

## 3. PR 6 : tester le bouton Stop sur la RTX 4070 avec qwen3:8b

### Que mesure GPU-Util, et que mesure la mémoire utilisée ?
- **GPU-Util** (dans `nvidia-smi`) : le pourcentage du temps, sur la dernière période de mesure, pendant lequel le GPU exécutait au moins un calcul (kernel). Il indique si le GPU travaille, pas combien de mémoire il occupe.
- **Mémoire utilisée** : la quantité de VRAM actuellement allouée (poids du modèle, cache de contexte).

Pendant le test du Stop, GPU-Util est retombé à ~0 % juste après le clic, alors que la mémoire est restée occupée. C'est la chute de GPU-Util qui prouve que le Stop marche : Ollama a arrêté de générer.

### Pourquoi la mémoire reste-t-elle occupée après le Stop ?
Ollama garde le modèle (qwen3:8b) chargé en VRAM après une requête, même s'il ne calcule plus rien, pour que la requête suivante démarre plus vite. Par défaut, il le garde 5 minutes (`keep_alive`). Arrêter la génération ne décharge pas le modèle.

## 4. Git : comparer une branche avec main

### Pourquoi comparer avec `origin/main...branche` plutôt qu'avec le `main` local ?
Le `main` local ne bouge que quand on fait `git pull` dessus. Quand une PR est fusionnée sur GitHub, il reste en retard sur `origin/main`. `origin/main` est mis à jour par `git fetch` et reflète l'état réel du dépôt distant.

Si la branche a fusionné `main` entre-temps (comme `feat/chat-page` avec « Fusion de main (CI et formatage Ruff) »), une comparaison avec un `main` local périmé afficherait à tort les commits déjà fusionnés sur GitHub (ici la CI et le formatage Ruff) comme s'ils appartenaient à la branche. Avec `origin/main` (après `git fetch`), on ne voit que le vrai travail de la branche.

**Les trois points** : `git diff origin/main...branche` compare la branche à son ancêtre commun avec `origin/main` (le merge-base). On ne voit donc que les changements faits sur la branche, pas ceux arrivés sur main depuis. Avec deux points (`origin/main..branche`), `git diff` compare directement les deux bouts, et les nouveautés de main apparaîtraient comme des retraits.

## 5. PR 7 : les erreurs dans la page de chat (en attente de la review de Théo)

### Que fait `fetch` quand le serveur répond avec un statut d'erreur, par exemple 503 ?
Rien de spécial : la promesse de `fetch` est **résolue**, pas rejetée. Pour `fetch`, une réponse HTTP reste une réponse, quel que soit son statut. C'est `response.ok` qui signale l'erreur : il vaut `false` dès que `response.status` est en dehors de 200 à 299 (ici `status === 503`). Il faut donc le tester soi-même.

`fetch` n'est vraiment rejeté (avec un `TypeError`) que s'il n'y a pas de réponse HTTP du tout : erreur réseau, connexion refusée, CORS bloqué. Une requête annulée (via `AbortController`) rejette aussi la promesse, mais avec une `AbortError` (un `DOMException`), pas un `TypeError`. Dans les deux cas, c'est une `Error`. (Le `.catch` qui affiche « serveur injoignable » dans l'état de l'API, c'est celui du `fetch('/api/health')` dans le `useEffect`, autre chose.)

### Que devient un `throw` écrit dans un `try` ? Quelle portion de code faut-il donc mettre dans le `try` ?
Un `throw` dans un `try` interrompt le `try` et part directement dans le `catch` associé. Il faut donc ne mettre dans le `try` que le code qui peut échouer et dont on veut gérer l'échec à cet endroit.

Dans `handleSubmit`, le petit `try` n'entoure que `await response.json()`, qui peut échouer si le corps n'est pas du JSON (backend éteint). Son `catch {}` vide sert à garder le texte par défaut. `throw new Error(message)` est placé **après** ce `try`. S'il était dedans, il serait attrapé par ce `catch {}` vide et avalé : l'erreur n'arriverait jamais au `catch` extérieur, qui affiche le message dans le chat.

### Pourquoi la variable d'un `catch` est-elle de type `unknown` en TypeScript, et que vérifie `instanceof` ?
En JavaScript, on peut lancer n'importe quoi avec `throw` (une chaîne, un nombre, un objet…), pas seulement une `Error`. TypeScript ne peut donc rien garantir et type la variable en `unknown`. `error instanceof Error` vérifie à l'exécution que la valeur est bien une `Error`, ce qui permet d'utiliser `error.message`.

Si la valeur lancée n'est pas une `Error`, on n'entre pas dans le `if` : rien n'est logué dans la console, et le chat affiche le texte par défaut du `catch` extérieur, « Serveur injoignable ».

### Pourquoi tester `typeof detail === "string"` avant d'afficher `detail` ?
Parce que `detail` n'est pas toujours une chaîne. Sur une 503, le backend fait `HTTPException(detail="Le modèle local est indisponible")` : c'est une chaîne. Sur une **422** (validation Pydantic), FastAPI met dans `detail` un **tableau d'objets** (`[{ "type": …, "loc": [...], "msg": …, "input": … }]`). Afficher ce tableau comme contenu d'un message casserait l'affichage : React refuse un objet comme enfant (« Objects are not valid as a React child »), et le type `Message` attend une `string`. Avec le test, on garde le texte par défaut dans ce cas.

Depuis la page, un message vide ne peut pas déclencher cette 422 : `handleSubmit` fait `if (trimmedMessage === "") return` avant tout envoi. Le cas réel, c'est un message de **plus de 4000 caractères** : `UserMessageRequest` impose `max_length=4000` sur `content` (après suppression des espaces aux bords, `str_strip_whitespace=True`), et la page n'a pas de limite de longueur côté front.

### Quand la page affiche-t-elle « Le serveur est injoignable » ?
Seulement si **les deux conditions** sont réunies :
1. `!response.ok` (statut hors 200 à 299) ;
2. et on ne trouve pas de `detail` texte dans le corps : soit `response.json()` échoue (corps vide ou pas du JSON, par exemple la 500 renvoyée par le proxy Vite quand le backend est éteint), soit `detail` n'est pas une chaîne (la 422).

Avec une 503 de `/chat`, le corps contient `detail: "Le modèle local est indisponible"` : c'est ce texte-là qui s'affiche, pas le texte par défaut.

**Les deux libellés** : le `catch` extérieur a son propre texte par défaut, « Serveur injoignable ». Il ne s'affiche que si la valeur attrapée n'est pas une `Error`, ce qui n'arrive presque jamais : même quand `fetch` est vraiment rejeté, c'est un `TypeError` (donc une `Error`), et le chat affiche alors son message brut du navigateur (« Failed to fetch » sur Chrome). Remarques pour la review de Théo sur la PR 7 :
- harmoniser les deux libellés (« Le serveur est injoignable » / « Serveur injoignable ») ;
- sur une 422, le serveur répond bien, donc « Le serveur est injoignable » est trompeur ;
- sur un vrai échec réseau, l'utilisateur voit « Failed to fetch » au lieu d'un message en français.
