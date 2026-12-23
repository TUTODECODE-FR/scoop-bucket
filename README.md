# Dépôt Scoop de TUTODECODE

Installer les applications de l'association TUTODECODE sous Windows avec [Scoop](https://scoop.sh) :

```powershell
scoop bucket add tutodecode https://github.com/TUTODECODE-FR/scoop-bucket
scoop install tutodecode/t2decode
```

| Manifeste | Application |
| :--- | :--- |
| `t2decode` | [T2DECODE](https://github.com/TUTODECODE-FR/T2DECODE) : apprendre les réseaux, Linux et la cybersécurité hors ligne. |
| `t2c-phantom` | [T2C Phantom](https://github.com/TUTODECODE-FR/T2C-Phantom) : réseau de pairs pseudonymes pour des sites signés (pré-version). |
| `tdc-studio` | [TDC Studio](https://github.com/TUTODECODE-FR/tdc-sdk) : écrire des cours au format `.tdc`. Ajouté à la première release signée. |

Mise à jour : `scoop update <manifeste>`.

## Mises à jour automatiques

Toutes les 6 heures, `.github/workflows/update.yml` lit la dernière release de chaque application.

- T2DECODE et TDC Studio : le manifeste n'est modifié que si `SHA256SUMS.txt` porte une signature Sigstore valide, émise par `release.yml` du dépôt de l'application pour l'étiquette exacte.
- T2C Phantom : sa release ne signe pas encore `SHA256SUMS.txt`. La somme est lue sur GitHub, et l'exécutable est signé Authenticode par l'association.

Scoop vérifie ensuite la somme du zip à chaque installation.
