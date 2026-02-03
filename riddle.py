import requests
import json

# This program generates a random riddle from the Riddles API

print("This program generates kid-friendly riddles using the Riddles API. \n"
      "It requires an internet connection and valid authentication.")

try:
    # Make a GET request to the Riddles API
    response = requests.get(
        "https://riddles-api.vercel.app/random",
        params={
            "type": "kid_friendly",  # specify type of riddle you want (e.g., kid_friendly, adult)
            "format": "json"          # request JSON format in response
        }
    )

    # Check if the request was successful
    if response.status_code == requests.codes.ok:
        data = json.loads(response.text)
        if isinstance(data, dict) and "text" in data:
            print(f"\nHere's a riddle for you:\n{data['text']}")
        else:
            print("\nThe API did not return valid data. Please check the internet connection.")
    else:
        print(f"Failed to fetch riddle from the Riddles API. Status code: {response.status_code}")

except Exception as e:
    print(f"An error occurred while fetching a riddle. Error message: {str(e)}")