import webbrowser
import sys
import urllib.parse

# The base URL for a Google Scholar search
base_url = "https://scholar.google.com/scholar?q="

if len(sys.argv) > 1:
    # Join all command-line arguments to form the search query
    query = " ".join(sys.argv[1:])
    # Properly encode the query for the URL (e.g., replace spaces with '+')
    encoded_query = urllib.parse.quote_plus(query)
    # Construct the final URL
    search_url = base_url + encoded_query
    
    print(f"Searching for '{query}' on Google Scholar...")
    # Open the URL in a new browser tab
    webbrowser.open(search_url)
else:
    print("Please provide a topic to search for.")
    print("Usage: python scholar_search.py your topic here")



