import argparse
import requests
from bs4 import BeautifulSoup
import json
from pathlib import Path
import qrcode
from tqdm import tqdm
import unicodedata
import re

class Game:
    name: str = ""
    description: str = ""
    genre: list[str] = []
    developers: list[str] = []
    inputs: list[str] = ["Keyboard", "Mouse"]
    link: str = ""

    def json(self):
        d = dict()
        d["name"] = self.name
        d["description"] = self.description
        d["genre"] = self.genre
        d["developers"] = self.developers
        d["supported_controls"] = self.inputs
        d["download_link"] = self.link
        return d


def clean_folder_name(name, max_length = 30) -> str:
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()

    # Remove invalid characters (Windows + Unix safe)
    name = re.sub(r'[<>:"/\\|?*\x00-\x1F]', '', name)

    # Replace multiple spaces or dots with single space
    name = re.sub(r'\s+', ' ', name).strip()

    # Remove trailing dots and spaces (Windows issue)
    name = name.rstrip('. ')

    # Limit length
    return name[:max_length] or "untitled"

def get_downloaded_games() -> list[str]:
    p = Path("games")
    fnames = [e.name for e in p.iterdir() if e.is_dir()]
    return fnames

def scrape_game_site(site) -> Game:
    print("\nDOWNLOADING -- " + site)

    res = requests.get(site)
    soup = BeautifulSoup(res.content, 'html.parser')

    game = Game()
    game.developers.clear()
    game.genre.clear()
    game.link = site

    name = soup.find("h1", class_="game_title")
    if name:
        game.name = name.text.strip()

    desc = soup.find("div", class_="formatted_description")
    if desc:
        for para in desc.find_all(['h1', 'h2', 'h3', 'p']):
            if para.text != "":
                game.description += para.text.strip() + '\n'

    for tr in soup.select('div.game_info_panel_widget table tr'):
        tds = tr.find_all('td')
        title = tds[0].text.strip()
        content = tds[1]

        if title == "Genre":
            game.genre = [inp.text.strip() for inp in content.find_all('a')]
        elif title == "Author" or title == "Authors":
            game.developers = [inp.text.strip() for inp in content.find_all('a')]
        elif title == "Inputs":
            for inp in [inp.text.strip() for inp in content.find_all('a')]:
                if inp == 'Keyboard' or inp == 'Mouse':
                    continue
                if 'controller' in inp and 'Controller' not in game.inputs:
                    game.inputs.append('Controller')

    return game

def main():
    parser = argparse.ArgumentParser(description="UnRequested. A helper tool for UnENDING to download games from itch.io for you!")
    parser.add_argument('--dl', help="Specify the download text file (itch links separated per line)")
    parser.add_argument('--clean', action="store_true", help="Redownload all games in the list.")

    args = parser.parse_args()

    dl_file: str = 'default_dl.txt' if args.dl is None else args.dl

    # @TODO work on this in the future
    # game_lib = get_downloaded_games()

    with open(dl_file) as file:
        links = [line.rstrip() for line in file]
            
        for link in tqdm(links):
            game = scrape_game_site(link)

            fpath = f'games/{clean_folder_name(game.name)}'
            folder = Path(fpath)
            folder.mkdir(parents=True, exist_ok=True)
            
            with open(f'{fpath}/game.json', 'w') as j:
                j.write(json.dumps(game.json(), indent=4))
            
            # Download game itself
            dl_folder = Path(f'{fpath}/game')
            dl_folder.mkdir(parents=True, exist_ok=True)

            # Generate QR for download
            img = qrcode.make(link)
            img.save(f'{fpath}/qr.png')

if __name__ == "__main__":
    main()