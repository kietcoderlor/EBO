import openai

def grammar_score(text):
    try:
        messages = [
            {"role": "system", "content": "You are a helpful English teacher. Score grammar from 0 to 100."},
            {"role": "user", "content": f"Please score this: {text}"}
        ]
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=messages,
            max_tokens=50
        )
        content = response['choices'][0]['message']['content']
        score = int("".join([c for c in content if c.isdigit()]))
        return {"score": score}
    except:
        return {"score": 75}
