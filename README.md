# Dépôt Scoop de TUTODECODE

Installer [T2DECODE](https://github.com/TUTODECODE-FR/T2DECODE) sous Windows avec [Scoop](https://scoop.sh) :

```powershell
scoop bucket add tutodecode https://github.com/TUTODECODE-FR/scoop-bucket
scoop install tutodecode/t2decode
```

Mise à jour : `scoop update t2decode`.

## Mises à jour automatiques et signées

Toutes les 6 heures, `.github/workflows/update.yml` lit la dernière release de T2DECODE. Le manifeste n'est modifié que si `SHA256SUMS.txt` porte une signature Sigstore valide, émise par `release.yml` de TUTODECODE-FR/T2DECODE sur une étiquette `vX.Y.Z`. Scoop vérifie ensuite la somme du zip à chaque installation.
