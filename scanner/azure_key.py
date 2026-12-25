"""Put the Azure address and key in the private .env file, then send one small made-up picture to
see that they work.
python scanner/azure_key.py
"""

import getpass
import os
import sys
from PIL import Image, ImageDraw, ImageFont
from read_azure import ROOT, Azure

F = ROOT / '.env'


def ask():
    print('In the Azure page, open "Keys and Endpoint". Copy each value and paste it here.\n')
    address = input('Endpoint: ').strip().rstrip('/')
    if not (address.startswith('https://') and address.endswith('.azure.com')):
        sys.exit(
            'That does not look like the endpoint. It starts with https:// and ends with '
            '.azure.com. Nothing was saved.'
        )
    key = getpass.getpass('KEY 1 (it stays hidden while you paste, then press Return): ').strip()
    if len(key) < 30 or ' ' in key:
        sys.exit('That does not look like a key. Nothing was saved.')
    F.write_text(
        f'# Private. Never put this on GitHub.\nAZURE_ENDPOINT={address}/\nAZURE_KEY={key}\n'
    )
    os.chmod(F, 0o600)
    print('\nSaved in the private file .env')


if __name__ == '__main__':
    if not F.exists() or '--again' in sys.argv:
        ask()
    test = Image.new('RGB', (640, 200), 'white')
    ImageDraw.Draw(test).text(
        (60, 60), 'USE BY 30/09/2021', fill='black', font=ImageFont.load_default(52)
    )
    r = Azure().read(test)
    said = ' '.join(l[0] for l in r['lines'])
    print(
        f'It works. Azure read "{said}" in {r["seconds"]} seconds.'
        if '30/09/2021' in said
        else f'Azure answered, but read "{said}". Tell Claude.'
    )
