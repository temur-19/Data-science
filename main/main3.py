import os
import shutil
import subprocess
import sys


def create_folder():
    path = 'newdir'
    try:
        shutil.rmtree(path)
    except:
        "No such directory"
    os.mkdir('newdir')
    file = open("newdir/main.py", 'w')
    file.close()
    with open("newdir/main.py", 'w', encoding="utf-8") as file:
        file.write("print('Hello world')")
def run_file():
    subprocess.run([sys.executable, "newdir/main.py"])
    
create_folder()
run_file()