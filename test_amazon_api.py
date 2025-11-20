from models.analysis import Analysis
import traceback

try:
    products = Analysis.fetch_amazon_data('iPhone')
    print('Products length:', len(products))
    if products:
        print('First product price:', products[0].get('product_price'))
        lowest_price = Analysis.get_lowest_price(products)
        print('Lowest price:', lowest_price)
except Exception as e:
    print('Error:', e)
    traceback.print_exc()
