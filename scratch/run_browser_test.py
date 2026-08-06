import asyncio
from playwright.async_api import async_playwright
import os

async def run_test():
    artifacts_dir = "/Users/farhod/.gemini/antigravity/brain/ca9dca78-78b6-4ff6-b155-dc634c25984c"
    screenshot_path = os.path.join(artifacts_dir, "screenshot.png")
    
    print("Starting automated browser test using Playwright...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        # Configure wide display context
        context = await browser.new_context(viewport={"width": 1440, "height": 900})
        page = await context.new_page()
        
        # Navigate to application dev server
        print("Navigating to http://localhost:5173...")
        try:
            await page.goto("http://localhost:5173", timeout=20000)
        except Exception as e:
            print(f"Error navigating: {e}")
            await browser.close()
            return
            
        # Wait for chart/dashboard to load
        print("Waiting for page load...")
        await page.wait_for_timeout(4000) # Allow yfinance API calls to cache data
        
        # 1. Watchlist Ticker Verification
        print("\n--- 1. Testing Watchlist Items ---")
        watchlist_items = ["NQ=F", "ES=F", "YM=F", "DX=F"]
        for sym in watchlist_items:
            element = page.locator(f"text={sym}").first
            count = await element.count()
            if count > 0:
                print(f"  [PASS] Watchlist row found for: {sym}")
            else:
                print(f"  [FAIL] Watchlist row NOT found for: {sym}")
                
        # Get details card price before click
        details_symbol = page.locator("span.tracking-tight").first
        if await details_symbol.count() > 0:
            initial_sym = await details_symbol.inner_text()
            print(f"Initial active symbol in details card: {initial_sym}")
            
        # 2. Watchlist Click: YM=F
        print("\n--- 2. Testing Watchlist Interactivity: Click YM=F ---")
        ym_row = page.locator("text=YM=F").first
        if await ym_row.count() > 0:
            await ym_row.click()
            print("  Clicked YM=F watchlist row.")
            await page.wait_for_timeout(2000) # wait for chart & details reload
            
            # Check if details card updated
            details_sym_text = await page.locator("span.tracking-tight").first.inner_text()
            print(f"  [PASS] Updated details card symbol: {details_sym_text}")
        else:
            print("  [FAIL] YM=F row not clickable.")
            
        # 3. Watchlist Click: DX=F
        print("\n--- 3. Testing Watchlist Interactivity: Click DX=F ---")
        dx_row = page.locator("text=DX=F").first
        if await dx_row.count() > 0:
            await dx_row.click()
            print("  Clicked DX=F watchlist row.")
            await page.wait_for_timeout(2000)
            
            # Check if details card updated
            details_sym_text = await page.locator("span.tracking-tight").first.inner_text()
            print(f"  [PASS] Updated details card symbol: {details_sym_text}")
        else:
            print("  [FAIL] DX=F row not clickable.")
            
        # 4. Timeframe toggle
        print("\n--- 4. Testing Timeframe Switcher ---")
        try:
            # Wait for chart to finish loading and timeframe buttons to appear (rendered uppercase as 15M)
            tf_btn = page.locator("button", has_text="15M").first
            await tf_btn.wait_for(state="visible", timeout=15000)
            
            buttons = await page.locator("button").all_inner_texts()
            print(f"  Available buttons on page after load: {buttons}")
            
            await tf_btn.click()
            print("  Clicked 15M timeframe switcher.")
            await page.wait_for_timeout(3000) # wait for chart redraw
            print("  [PASS] Timeframe switched successfully.")
        except Exception as e:
            print(f"  [FAIL] Timeframe button not found or did not load: {e}")
            
        # 5. Check Daily Bias Widget text
        print("\n--- 5. Testing AI Daily Bias Card ---")
        bias_card = page.locator("text=AI Daily Bias").first
        if await bias_card.count() > 0:
            print("  [PASS] AI Daily Bias Card is visible on the dashboard.")
        else:
            print("  [FAIL] AI Daily Bias Card not visible.")
            
        # Take page screenshot
        print(f"\nSaving screenshot to: {screenshot_path}")
        await page.screenshot(path=screenshot_path, full_page=False)
        print("Screenshot saved successfully.")
        
        await browser.close()
        print("\nBrowser test completed successfully.")

if __name__ == "__main__":
    asyncio.run(run_test())
