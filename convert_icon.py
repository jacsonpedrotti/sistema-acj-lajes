from PIL import Image
import os

# Carregar a imagem PNG
img = Image.open('acjlajes.png')

# Redimensionar para tamanhos comuns de ícone
sizes = [(16,16), (32,32), (48,48), (64,64), (128,128), (256,256)]
img.save('acjlajes.ico', sizes=sizes) 