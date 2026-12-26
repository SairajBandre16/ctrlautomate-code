from PIL import Image, ImageOps

im = Image.open("Landscape_6.jpg")
print(im.size, im.getexif().get(0x0112))  # (1200, 1800) 6  <- stored tall, shown wide

upright = ImageOps.exif_transpose(im)  # rotates the pixels and removes the tag
print(upright.size)                    # (1800, 1200)
