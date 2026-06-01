import time, json, re
from playwright.sync_api import sync_playwright


# store all details 
captured_product_urls = []
Api_final_data = []

# API 
def handle_response(response):
    if "layout/search" in response.url and response.status == 200:
        try:
            data = response.json()
            snippets = data.get("response", {}).get("snippets", [])

            for item in snippets:
                try:
                    stepper_data = item.get("data", {}).get("stepper_data_v2", {})
                    increment_actions = stepper_data.get("increment_actions", {})
                    default_actions = increment_actions.get("default", [])

                    if not default_actions:
                        continue

                    add_to_cart = default_actions[0].get("add_to_cart", {})
                    cart_item = add_to_cart.get("cart_item", {})

                    product_id = cart_item.get("product_id")
                    product_name = cart_item.get("product_name")

                    if not product_id or not product_name:
                        continue

                    # SLUG CREATION 
                    slug = product_name.lower()
                    slug = re.sub(r"[()]", "", slug)  # remove brackets
                    slug = re.sub(r"[^a-z0-9\s-]", "", slug)  # remove special chars
                    slug = re.sub(r"\s+", "-", slug)  # spaces -> hyphen
                    slug = re.sub(r"-+", "-", slug).strip("-")  # remove multiple hyphens

                    product_url = f"https://blinkit.com/prn/{slug}/prid/{product_id}"
                    
                    if product_url not in captured_product_urls:
                        captured_product_urls.append(product_url)
                        print(f"[API Captured] ID: {product_id} | Name: {product_name}")

                except Exception:
                    pass
        except Exception:
            pass

    elif "v1/layout/product/391805" in response.url and response.status == 200:
        all_data = data.get('response', {}).get('snippets', [])
        video = []
        images = []
        product = {}
        product_varient = []
        attributes = {}

        seo = data.get('response', {}).get('tracking', {}).get('le_meta', {}).get('custom_data', {}).get('seo', {})
        all_att = seo.get('attributes', [])
        brand = seo.get('brand')

        for d in all_att:
            attributes[d.get('name')] = d.get('value')

        for s_data in all_data:
            items = s_data.get('data', {}).get('itemList')
            if items:
                for image in items:
                    media = image.get('data', {}).get('media_content', {})
                    if media.get('media_type') == 'video':
                        video.append(media.get('video', {}).get('url'))
                    if media.get('media_type') == 'image':
                        images.append(media.get('image', {}).get('url'))

            identity = s_data.get('data', {}).get('identity')
            if identity and identity.get('id') == 'variant_horizontal_rail':
                variants = s_data.get('data', {}).get('horizontal_item_list', [])
                for v in variants:
                    product_varient.append({
                        'name': v.get('tracking', {}).get('click_map', {}).get('name'),
                        'weight': v.get('data', {}).get('title', {}).get('text'),
                        'price': v.get('tracking', {}).get('click_map', {}).get('price'),
                        'is_selected': v.get('data', {}).get('selection_config', {}).get('is_selected')
                    })

        if product_varient:
            for s_product in product_varient:
                if s_product.get('is_selected'):
                    product['name'] = s_product.get('name')
                    product['weight'] = s_product.get('weight')
                    product['price'] = s_product.get('price')
                    product['currency'] = 'INR'
        else:
            product['name'] = seo.get('product_name')
            product['price'] = seo.get('price')
            product['weight'] = attributes.get('Unit')
            product['currency'] = 'INR'

        photos = {'video': video, 'images': images}

        data = {
            'name':product.get('name'),
            'brand':brand,
            'price':product.get('price'),
            'weight':product.get('weight'),
            'currency':product.get('currency'),
            'product_varient':product_varient,
            'Gallary':photos,
            'attributes':attributes
        }

        Api_final_data.append(data)

        return (
                data.get('name'),
                data.get('brand'),
                data.get('price'),
                data.get('weight'),
                data.get('currency'),
                json.dumps(data.get('product_varient') or {}),
                json.dumps(data.get('Gallary') or {}),
                json.dumps(data.get('attributes') or {})
            )
    

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()

    page.on("response", handle_response)

    print("Blinkit Opening!!!")
    page.goto('https://blinkit.com/?srsltid=AfmBOopDxw9dvV8LZsZyOeOAeuPK8GdePei8Ur9B5Rtv3P__zIiZNYuB')

    page.wait_for_timeout(3000)
    page.content()
    
    # TYPE (searching location)
    page.locator("//input[contains(@class,'LocationSearchBox__InputSelect')]").fill("380006")
    page.wait_for_timeout(2000)
    
    # CLICK location item
    page.click("//div[contains(@class,'LocationSearchList')]")
    page.wait_for_timeout(3000)
    
    # Click on search trigger
    page.click("//div[contains(@class,'SearchBar__AnimationWrapper')]")
    
    # Type product name (Search 'rice')
    page.locator("//input[contains(@class,'SearchBarContainer')]").fill("rice")
    page.keyboard.press("Enter") # Press the 'Enter' 
    page.wait_for_timeout(3000)

    # SCROLLING for the getting more data
    page.evaluate("window.scrollBy(0, 1000)")
    page.wait_for_timeout(2000)
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    page.wait_for_timeout(3000) 
    
    # Searching all products basic info          
    product_name = page.locator("//div[contains(@class,'tw-text-300 tw-font-semibold tw-line-clamp-2')]").all_inner_texts()
    product_weight = page.locator("//div[contains(@class,'tw-text-200 tw-font-medium tw-line-clamp-1')]").all_inner_texts()
    product_price = page.locator("//div[contains(@class,'tw-text-200 tw-font-semibold')]").all_inner_texts()

    print("\n--- HTML Selector Results ---")
    print("name count:", len(product_name))
    print("weight count:", len(product_weight))
    print("price count:", len(product_price))

    all_products = []
    for name, weight, price in zip(product_name, product_weight, product_price):
        product_data = {
            "name": name,
            "weight": weight,
            "price": price
        }
        all_products.append(product_data)

    print(f"\n--- API  {len(captured_product_urls)} Links Generated  ---")


    dynamic_scraped_data = []
    
    print(f"\n--- Total {len(captured_product_urls)} links scrape ---")

    for url in captured_product_urls: 
        print(f"\n[Dynamic Loop] Opening: {url}")
        try:
            page.goto(url)
            
            name_selector = "//div[contains(@class,'tw-text-500 tw-font-extrabold')]"
            page.wait_for_selector(name_selector, timeout=15000)
            
            page.evaluate("window.scrollBy(0, 300)")
            page.wait_for_timeout(1500) 
            
            print("=============== Single page Data Loading ========================")
            
            try:
                name = page.locator("//div[contains(@class,'tw-text-500 tw-font-extrabold tw-line-clamp-50')]").inner_text()
            except:
                name = "N/A"

            try:
                weight = page.locator("//div[contains(@class,'tw-text-300 tw-font-semibold')]").first.inner_text()
            except:
                weight = "N/A"
                
            try:
                discount_price = page.locator("//div[contains(@class,'tw-text-400 tw-font-bold')]").inner_text()
            except:
                discount_price = "N/A"
                
            try:
                original_price = page.locator("//span[contains(@class,'tw-text-grey-700 tw-text-300 tw-font-medium tw-line-through')]").inner_text()
            except:
                original_price = "N/A"

            try:
                discount = page.locator("//div[contains(@class,'tw-text-050 tw-font-bold')]").first.inner_text()
            except:
                discount = "0%"

            try:
                product_img_url = page.locator('img[src*="grofers.com"]').first.get_attribute("src")
            except:
                product_img_url = "N/A"
            
            try:
                other_details = page.locator("//div[contains(@class,'GrofersPromises__PDPPromiseContainer-sc-1uzjcwr-0 hfysjV')]").inner_text()
            except:
                other_details = ""

            single_product = {
                "url": url,
                "name": name,
                "weight": weight,
                "discount_price": discount_price,
                "original_price": original_price,
                "discount": discount,
                "product_url": product_img_url,     
                "other_details": other_details
            }
            
            print(f"Successfully Scraped: {name}")
            dynamic_scraped_data.append(single_product)
            
        except Exception as e:
            print(f"Error or Timeout on page {url}: {e}")

    all_data = {
        "search_results": all_products,
        "captured_api_urls": captured_product_urls,
        "single_page_details": dynamic_scraped_data
    }

    api_data = {
        "API_DATA" : Api_final_data
    }

    # Save to JSON
    # with open("scraped_data.json", "w", encoding="utf-8") as json_file:
    #     json.dump(all_data, json_file, indent=4, ensure_ascii=False)

    with open("API_data.json", "w", encoding="utf-8") as json_file:
        json.dump(api_data, json_file, indent=4, ensure_ascii=False)

    print("\nData saved to scraped_data.json")
    browser.close()
    print("Done!!!")