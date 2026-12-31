"""Cuts the person out of the photo, so that a giant word can stand behind them. Run once: studio/py cut THIS_FILE FOLDER"""
import pathlib, sys; from PIL import Image; from rembg import new_session, remove
d = pathlib.Path(sys.argv[1])/'assets/photos'; im = Image.open(d/'aldrin.jpg').convert('RGB'); im.thumbnail((2400, 2400)); im.save(d/'aldrin.jpg', quality=94); remove(im, session=new_session('isnet-general-use'), post_process_mask=True).save(d/'man.png'); print('the man stands alone in', d/'man.png')
