import sys
from survey_filler_http import SurveyFillerHTTP
from concurrent.futures import ThreadPoolExecutor

def run_test(url, count=20):
    print(f"Starting Phase 1 Verification: Filling {count} surveys for URL: {url}")
    
    success_count = 0
    failed_count = 0
    
    def fill_one(i):
        nonlocal success_count, failed_count
        print(f"Attempt {i+1} starting...")
        filler = SurveyFillerHTTP()
        try:
            # We will use no specific weights here, falling back to random
            result = filler.fill_survey(url)
            if result:
                success_count += 1
                print(f"Attempt {i+1} SUCCESS")
            else:
                failed_count += 1
                print(f"Attempt {i+1} FAILED")
        except Exception as e:
            failed_count += 1
            print(f"Attempt {i+1} ERROR: {e}")
        finally:
            filler.close()

    # Using local safe concurrency (3 threads max)
    with ThreadPoolExecutor(max_workers=3) as executor:
        for i in range(count):
            executor.submit(fill_one, i)
            
    print("-" * 30)
    print("Verification Completed")
    print(f"Total Attempts: {count}")
    print(f"Successful: {success_count}")
    print(f"Failed: {failed_count}")
    print(f"Success Rate: {(success_count/count)*100:.1f}%")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python verify_phase1.py <survey_url> [count]")
        sys.exit(1)
        
    survey_url = sys.argv[1]
    test_count = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    run_test(survey_url, test_count)
