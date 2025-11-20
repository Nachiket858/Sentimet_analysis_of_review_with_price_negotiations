from models.database import analyses_collection
from bson.objectid import ObjectId
import os
import json
import http.client
import urllib.parse
from dotenv import load_dotenv
from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline

load_dotenv()

# Load local sentiment analysis model
local_dir = r"model_files"
tokenizer = AutoTokenizer.from_pretrained(local_dir, local_files_only=True)
model = AutoModelForSequenceClassification.from_pretrained(local_dir, local_files_only=True)
sentiment_analyzer = pipeline("sentiment-analysis", model=model, tokenizer=tokenizer)


class Analysis:
    def __init__(self, user_id, product_name, product_price, reviews, sentiment, feedback):
        self.user_id = user_id
        self.product_name = product_name
        self.product_price = product_price
        self.reviews = reviews
        self.sentiment = sentiment
        self.feedback = feedback

    @staticmethod
    def analyze_sentiment(product_name, product_price, reviews, lowest_price=None):
        # Analyze each review individually
        positive_count = 0
        negative_count = 0

        for review in reviews:
            result = sentiment_analyzer(review)
            label = result[0]['label'].lower()
            if 'positive' in label:
                positive_count += 1
            elif 'negative' in label:
                negative_count += 1

        # Determine overall sentiment
        if positive_count > negative_count:
            sentiment = "Positive"
        elif negative_count > positive_count:
            sentiment = "Negative"
        else:
            sentiment = "Mixed"

        # Generate feedback
        feedback = f"Out of {len(reviews)} reviews: {positive_count} positive, {negative_count} negative."

        if lowest_price:
            if sentiment == "Positive":
                feedback += f" Product has good reviews and is priced competitively at ₹{product_price} compared to market price ₹{lowest_price:.2f}."
            elif sentiment == "Negative":
                feedback += f" Product has poor reviews despite competitive pricing at ₹{product_price} vs market ₹{lowest_price:.2f}."
            else:
                feedback += f" Mixed reviews. Consider price ₹{product_price} vs market ₹{lowest_price:.2f}."
        else:
            if sentiment == "Positive":
                feedback += f" Product has good reviews at ₹{product_price}."
            elif sentiment == "Negative":
                feedback += f" Product has poor reviews at ₹{product_price}."
            else:
                feedback += f" Mixed reviews at ₹{product_price}."

        return sentiment, feedback

    @staticmethod
    def save_analysis(user_id, product_name, product_price, reviews):
        # Fetch Amazon data and get lowest price first
        amazon_products = Analysis.fetch_amazon_data(product_name)
        lowest_price, lowest_price_url = Analysis.get_lowest_price(amazon_products, product_name)

        # Now analyze sentiment with market price comparison
        sentiment, feedback = Analysis.analyze_sentiment(product_name, product_price, reviews, lowest_price)

        analysis_data = {
            'user_id': user_id,
            'product_name': product_name,
            'product_price': product_price,
            'reviews': reviews,
            'sentiment': sentiment,
            'feedback': feedback,
            'lowest_price': lowest_price,
            'lowest_price_url': lowest_price_url
        }
        result = analyses_collection.insert_one(analysis_data)
        return str(result.inserted_id)

    @staticmethod
    def get_user_analyses(user_id):
        return list(analyses_collection.find({'user_id': user_id}))

    @staticmethod
    def fetch_amazon_data(query):
        conn = http.client.HTTPSConnection("real-time-amazon-data.p.rapidapi.com")

        headers = {
            'x-rapidapi-key': "7baeb12c8emsh9e0d44e7386000ap143ac7jsn3a8ebde0d12e",
            'x-rapidapi-host': "real-time-amazon-data.p.rapidapi.com"
        }

        encoded_query = urllib.parse.quote(query)
        conn.request("GET", f"/search?query={encoded_query}&country=US", headers=headers)

        res = conn.getresponse()
        data = res.read()
        decoded_data = data.decode("utf-8")

        try:
            response_data = json.loads(decoded_data)
            if "data" in response_data and "products" in response_data["data"]:
                return response_data["data"]["products"]
            return []
        except json.JSONDecodeError:
            print("❌ Failed to parse Amazon API response")
            return []

    @staticmethod
    def get_lowest_price(products, original_query):
        if not products:
            return None, None

        # Consider only the first 4 products to avoid irrelevant results
        relevant_products = products[:4]

        prices = []
        product_urls = []
        for product in relevant_products:
            if 'product_price' in product and product['product_price']:
                try:
                    # Remove currency symbols and convert to float (prices are in USD, convert to INR)
                    price_str = product['product_price'].replace('$', '').replace(',', '').strip()
                    price = float(price_str) * 83  # Approximate USD to INR conversion
                    prices.append(price)
                    product_urls.append(product.get('product_url', ''))
                except (ValueError, AttributeError):
                    continue
        if prices:
            min_price = min(prices)
            min_index = prices.index(min_price)
            return min_price, product_urls[min_index]
        return None, None

    @staticmethod
    def negotiate_price(lowest_price, offer):
        """
        Validates a negotiation offer based on the lowest price.

        Args:
            lowest_price (float): The lowest price fetched from Amazon.
            offer (float): The user's offered price.

        Returns:
            tuple: (is_accepted: bool, message: str)
                - If accepted: (True, "Offer accepted! Final price: <offer>")
                - If rejected: (False, rejection message with range)
        """
        if lowest_price is None or lowest_price <= 0:
            return False, "No valid lowest price available for negotiation."

        min_negotiation_price = lowest_price * 0.95

        # Check for negative or zero values
        if offer <= 0:
            return False, "Invalid offer: No negative or zero values are accepted."

        # Check if offer is within acceptable range
        if offer >= min_negotiation_price and offer <= lowest_price:
            return True, f"Offer accepted! Final price: ₹{offer:.2f}"
        elif offer < min_negotiation_price:
            return False, f"Offer too low. Please increase your budget."
        else:
            # Offer > lowest_price, though unlikely, handle gracefully
            return False, f"Offer too high."
