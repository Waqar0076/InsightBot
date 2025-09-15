from transformers import pipeline

def download_model():
    """
    This script downloads and caches the AI summarization model.
    Run this file once from your terminal to avoid download delays in the app.
    """
    model_name = "sshleifer/distilbart-cnn-12-6"
    print(f"--- Starting download for model: {model_name} ---")
    print("This may take a while depending on your internet connection. Please be patient.")
    
    try:
        # This line triggers the download and caches the model
        pipeline("summarization", model=model_name)
        print("\n--- ✅ Model downloaded and cached successfully! ---")
        print("You can now run the main Streamlit application.")
    except Exception as e:
        print(f"\n--- ❌ An error occurred during download: {e} ---")
        print("Please check your internet connection and try again.")

if __name__ == "__main__":
    download_model()
