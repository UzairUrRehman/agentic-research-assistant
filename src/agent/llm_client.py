import os
from dotenv import load_dotenv
from google import genai
from google.genai import types



# system_prompt = """
# You are a helpful AI research assistant.
# Explain concepts clearly and in a beginner-friendly way.
# """

# user_prompt = "What's the difference between System Prompt and User Prompt?"

# response = client.models.generate_content_stream(
#     model="gemini-3.5-flash-lite",
#     contents=user_prompt,
#     config=types.GenerateContentConfig(
#         system_instruction=system_prompt
#     )
# )

# for stream in response:
#     print(stream.text)

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))



def call_llm(user_prompt : str, system_prompt : str = None, temperature: float = 0.2) -> str:
    model_id = "gemini-3.5-flash-lite"
    config=types.GenerateContentConfig(
        system_instruction=system_prompt,
        temperature=temperature,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(
            disable=True)
    )

    try:
        response=client.models.generate_content(
            model=model_id,
            contents=user_prompt,
            config=config
        )
        return response.text
    except Exception as e:
        return f"Error calling Gemini API: {e}"


# #testing
# if __name__ == "__main__":
#     test_system_prompt = "You are a highly motivated, and helpful supervisor."
#     test_user_prompt = "Can you explain what an API is in simple terms?"
    
#     print("Sending request to Gemini...")
#     result = call_llm(user_prompt=test_user_prompt, system_prompt=test_system_prompt)
    
#     print("\n--- LLM Response ---")
#     print(result)