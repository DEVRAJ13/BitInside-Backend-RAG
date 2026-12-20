import uvicorn
import logging
logging.basicConfig(level=logging.INFO)

# from src.utils.mailer import send_email
# send_email("acertv.172023@gmail.com", "Gmail SMTP test", "<b>Gmail works!</b>", "Gmail works!")

if __name__ == "__main__":
    uvicorn.run(
        "src.app:app", 
        host="127.0.0.1", 
        port=8000, 
        reload=True
        )
