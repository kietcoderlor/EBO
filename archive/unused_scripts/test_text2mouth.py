from Text2Mouth import Text2Mouth

t2m = Text2Mouth()

text = "I want to go to school"
mouth_sequence = t2m.convert(text)

print("Chuỗi mouth robot:", mouth_sequence)
