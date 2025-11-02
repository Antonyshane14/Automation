"""
Quick Booking Script - Stops at Step 4 (Book for Myself)
Runs multiple parallel sessions with all modules selected
"""

import asyncio
import logging
from test import GoetheBookingBot
from datetime import datetime


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(name)s] - %(levelname)s - %(message)s'
)


class QuickBookingManager:
    """Manage multiple booking sessions that stop at step 4."""
    
    def __init__(self, accounts: list, start_url: str, headless: bool = False):
        """
        Initialize quick booking manager.
        
        Args:
            accounts: List of dicts with 'email' and 'password' keys
            start_url: The booking URL
            headless: Whether to run in headless mode
        """
        self.accounts = accounts
        self.start_url = start_url
        self.headless = headless
        self.results = {}
    
    async def run_quick_booking(self, account: dict, account_index: int):
        """Run booking up to step 4 for a single account."""
        email = account['email']
        logger = logging.getLogger(f"Account-{account_index + 1}")
        
        try:
            logger.info(f"Starting quick booking for {email}")
            start_time = datetime.now()
            
            # Create a minimal bot instance (card_details not needed)
            bot = GoetheBookingBot(
                email=email,
                password=account['password'],
                card_details={'name': '', 'number': '', 'expiry': '', 'cvv': ''}  # Dummy values
            )
            
            # Run only until step 4
            await self.run_until_step_4(bot)
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            self.results[email] = {
                'status': 'SUCCESS',
                'duration': duration,
                'message': f'Reached step 4 in {duration:.2f} seconds'
            }
            logger.info(f"✅ SUCCESS for {email} - Duration: {duration:.2f}s")
            
        except Exception as e:
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds() if 'start_time' in locals() else 0
            
            self.results[email] = {
                'status': 'FAILED',
                'duration': duration,
                'error': str(e)
            }
            logger.error(f"❌ FAILED for {email} - Error: {str(e)}")
    
    async def run_until_step_4(self, bot: GoetheBookingBot):
        """Run booking process until step 4 (Book for myself)."""
        from playwright.async_api import async_playwright
        import os
        
        async with async_playwright() as p:
            browser = None
            try:
                # Launch Brave browser
                logger = logging.getLogger(bot.email.split('@')[0])
                logger.info("Launching Brave browser...")
                
                # Common Brave executable paths
                brave_paths = [
                    r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
                    r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe",
                    r"C:\Users\PREDATOR\AppData\Local\BraveSoftware\Brave-Browser\Application\brave.exe",
                ]
                
                # Try to find Brave executable
                brave_path = None
                for path in brave_paths:
                    if os.path.exists(path):
                        brave_path = path
                        logger.info(f"Found Brave at: {brave_path}")
                        break
                
                if not brave_path:
                    raise Exception("Brave browser not found. Please install Brave or check the installation path.")
                
                browser = await p.chromium.launch(
                    executable_path=brave_path,
                    headless=self.headless,
                    slow_mo=100,
                    args=['--incognito']  # Launch in incognito mode
                )
                
                # Create incognito context (private mode)
                context = await browser.new_context(
                    viewport={'width': 1920, 'height': 1080}
                )
                logger.info("Running in incognito (private) mode")
                bot.page = await context.new_page()
                
                # Set default timeouts
                bot.page.set_default_navigation_timeout(60000)
                bot.page.set_default_timeout(30000)
                
                # Navigate to start URL
                logger.info(f"Navigating to {self.start_url}")
                await bot.page.goto(self.start_url, wait_until="networkidle", timeout=60000)
                
                # Step 0: Handle cookie consent
                await bot.handle_cookie_consent()
                
                # Step 1: Click on city details button (clicks first available)
                logger.info("Step 1: Clicking city details...")
                if not await bot.click_city_details():
                    raise Exception("Failed to click city details button")
                
                # Step 2: Select modules
                logger.info("Step 2: Selecting modules...")
                if not await bot.select_modules():
                    raise Exception("Failed to select modules")
                
                # Step 2.5: Configure module checkboxes - ALL SELECTED (pass None)
                logger.info("Step 2.5: Keeping all modules selected...")
                await bot.configure_module_checkboxes(None)  # None = keep all checked
                
                # Step 3: Click continue
                logger.info("Step 3: Clicking continue after modules...")
                if not await bot.click_continue("after selecting modules"):
                    raise Exception("Failed to click continue after modules")
                
                # Step 4: Book for myself
                logger.info("Step 4: Clicking 'Book for myself'...")
                if not await bot.book_for_myself():
                    raise Exception("Failed to click 'Book for myself'")
                
                logger.info("="*60)
                logger.info("✅ REACHED STEP 4 - STOPPING HERE")
                logger.info("="*60)
                
                # Wait a bit to see the result
                await asyncio.sleep(5)
                
            except Exception as e:
                logger.error(f"Quick booking failed: {str(e)}")
                # Take screenshot on error
                if bot.page:
                    try:
                        await bot.page.screenshot(path=f"error_{bot.email}.png")
                        logger.info(f"Screenshot saved as error_{bot.email}.png")
                    except Exception as screenshot_error:
                        logger.warning(f"Could not save screenshot: {screenshot_error}")
                raise
            finally:
                # Ensure browser is closed even if there's an error
                if browser:
                    try:
                        await browser.close()
                        logger.info("Browser closed successfully")
                    except Exception as close_error:
                        logger.warning(f"Error closing browser: {close_error}")
    
    async def run_all_parallel(self):
        """Run all quick bookings in parallel."""
        logger = logging.getLogger("QuickBookingManager")
        logger.info(f"Starting {len(self.accounts)} parallel quick booking sessions...")
        logger.info("Will stop at Step 4 (Book for myself)")
        logger.info("All modules will be selected (checked)")
        logger.info("")
        
        # Create tasks for all accounts
        tasks = [
            self.run_quick_booking(account, idx)
            for idx, account in enumerate(self.accounts)
        ]
        
        # Run all tasks in parallel
        await asyncio.gather(*tasks, return_exceptions=True)
        
        # Print summary
        self.print_summary()
    
    def print_summary(self):
        """Print summary of all booking attempts."""
        logger = logging.getLogger("QuickBookingManager")
        logger.info("\n" + "="*80)
        logger.info("QUICK BOOKING SUMMARY (Step 1-4 Only)")
        logger.info("="*80)
        
        success_count = 0
        failed_count = 0
        
        for idx, (email, result) in enumerate(self.results.items(), 1):
            status = result['status']
            
            if status == 'SUCCESS':
                success_count += 1
                logger.info(f"✅ Session {idx}")
                logger.info(f"   Status: SUCCESS - Reached Step 4")
                logger.info(f"   Duration: {result['duration']:.2f}s")
            else:
                failed_count += 1
                logger.error(f"❌ Session {idx}")
                logger.error(f"   Status: FAILED")
                logger.error(f"   Error: {result.get('error', 'Unknown error')}")
            logger.info("")
        
        logger.info("="*80)
        logger.info(f"Total Sessions: {len(self.accounts)} | Success: {success_count} | Failed: {failed_count}")
        logger.info("="*80 + "\n")


# ============================================================================
# CONFIGURATION
# ============================================================================

def create_dummy_accounts(n: int):
    """
    Create n dummy accounts for parallel sessions.
    These are just placeholder accounts that will go through the booking flow
    without actual login (stops at step 4).
    
    Args:
        n: Number of parallel sessions to create
    """
    accounts = []
    for i in range(1, n + 1):
        accounts.append({
            'email': f'session{i}@dummy.com',
            'password': 'dummy_password'
        })
    return accounts


# ============================================================================
# MAIN EXECUTION
# ============================================================================

async def main():
    """Main entry point for quick parallel bookings."""
    
    logger = logging.getLogger("Main")
    
    # Configuration
    start_url = 'https://www.goethe.de/ins/in/en/spr/prf/gzb1.cfm'  # Change as needed
    headless = False  # Set to True to run without visible browsers
    
    # Ask user for number of parallel sessions
    print("="*80)
    print("QUICK BOOKING - PARALLEL SESSIONS (Stops at Step 4)")
    print("="*80)
    
    try:
        n = int(input("Enter number of parallel sessions (N): "))
        if n <= 0:
            print("❌ Number must be greater than 0")
            return
    except ValueError:
        print("❌ Invalid input. Please enter a number.")
        return
    
    # Create dummy accounts
    accounts = create_dummy_accounts(n)
    
    # Print configuration
    logger.info("")
    logger.info("="*80)
    logger.info("QUICK BOOKING CONFIGURATION")
    logger.info("="*80)
    logger.info(f"Start URL: {start_url}")
    logger.info(f"Total Parallel Sessions: {n}")
    logger.info(f"Headless Mode: {headless}")
    logger.info(f"Stops at: Step 4 (Book for myself)")
    logger.info(f"Modules: All selected (default)")
    logger.info("="*80)
    logger.info("")
    
    # Create and run quick booking manager
    manager = QuickBookingManager(
        accounts=accounts,
        start_url=start_url,
        headless=headless
    )
    await manager.run_all_parallel()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nQuick booking process interrupted by user.")
    except Exception as e:
        print(f"\n\nFatal error: {str(e)}")