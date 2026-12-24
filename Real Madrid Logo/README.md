# Real Madrid Logo Animation

Real Madrid loqosunu animasiyali mozaika kimi gosteren Python proqrami.
Loqo sekli `real_madrid.png` faylindan oxunur.

## Qurasdirma

Python 3 ve Tk/Tcl (Tkinter) qurasdirilmis olmalidir. Asagidaki emrle
asiliqliqlari qurasdirin:

```bash
python -m pip install -r requirements.txt
```

## Isletme

```bash
python real_madrid_logo.py
```

Rejim secmek ucun `dots`, `words`, `symbols` ve ya `pixels` arqumentlerinden
birini verin:

```bash
python real_madrid_logo.py pixels
```

Loqo sekilinin yolunu da arqument kimi gosterin:

```bash
python real_madrid_logo.py dots path/to/logo.png
```

Animasiya penceresinde `Space` novbeti rejime kecir, `R` ise animasiyani
yeniden basladir.
