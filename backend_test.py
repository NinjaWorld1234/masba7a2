#!/usr/bin/env python3
import requests
import sys
import json
from datetime import datetime
import uuid

class TasbihAPITester:
    def __init__(self, base_url="https://ummah-tasbih.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")
        
        self.test_results.append({
            "test": name,
            "success": success,
            "details": details
        })

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        if headers is None:
            headers = {'Content-Type': 'application/json'}

        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=10)

            success = response.status_code == expected_status
            details = f"Status: {response.status_code}"
            
            if not success:
                details += f", Expected: {expected_status}"
                try:
                    error_data = response.json()
                    details += f", Response: {error_data}"
                except:
                    details += f", Response: {response.text[:200]}"

            self.log_test(name, success, details)
            return success, response.json() if success and response.content else {}

        except Exception as e:
            self.log_test(name, False, f"Exception: {str(e)}")
            return False, {}

    def test_api_root(self):
        """Test API root endpoint"""
        return self.run_test("API Root", "GET", "", 200)

    def test_create_tasbih(self, creator_name="TestUser", goal=100):
        """Test creating a new Tasbih"""
        success, response = self.run_test(
            "Create Tasbih",
            "POST",
            "tasbih/create",
            200,
            data={"goal": goal, "created_by": creator_name}
        )
        return success, response.get('id') if success else None

    def test_get_tasbih(self, tasbih_id):
        """Test getting Tasbih by ID"""
        success, response = self.run_test(
            "Get Tasbih",
            "GET",
            f"tasbih/{tasbih_id}",
            200
        )
        return success, response

    def test_get_nonexistent_tasbih(self):
        """Test getting non-existent Tasbih"""
        fake_id = str(uuid.uuid4())
        return self.run_test(
            "Get Non-existent Tasbih",
            "GET",
            f"tasbih/{fake_id}",
            404
        )

    def test_join_tasbih(self, tasbih_id, participant_name="TestParticipant"):
        """Test joining a Tasbih"""
        return self.run_test(
            "Join Tasbih",
            "POST",
            f"tasbih/{tasbih_id}/join",
            200,
            data={"participant_name": participant_name}
        )

    def test_join_tasbih_duplicate(self, tasbih_id, participant_name):
        """Test joining Tasbih with duplicate name"""
        return self.run_test(
            "Join Tasbih (Duplicate)",
            "POST",
            f"tasbih/{tasbih_id}/join",
            200,
            data={"participant_name": participant_name}
        )

    def test_increment_tasbih(self, tasbih_id, participant_name="TestUser"):
        """Test incrementing Tasbih count"""
        return self.run_test(
            "Increment Tasbih",
            "POST",
            f"tasbih/{tasbih_id}/increment",
            200,
            data={"participant_name": participant_name}
        )

    def test_increment_completed_tasbih(self, tasbih_id, participant_name="TestUser"):
        """Test incrementing completed Tasbih (should fail)"""
        return self.run_test(
            "Increment Completed Tasbih",
            "POST",
            f"tasbih/{tasbih_id}/increment",
            400,
            data={"participant_name": participant_name}
        )

    def test_reset_tasbih(self, tasbih_id):
        """Test resetting Tasbih"""
        return self.run_test(
            "Reset Tasbih",
            "POST",
            f"tasbih/{tasbih_id}/reset",
            200
        )

    def test_reset_nonexistent_tasbih(self):
        """Test resetting non-existent Tasbih"""
        fake_id = str(uuid.uuid4())
        return self.run_test(
            "Reset Non-existent Tasbih",
            "POST",
            f"tasbih/{fake_id}/reset",
            404
        )

    def run_comprehensive_test(self):
        """Run comprehensive API test suite"""
        print("🚀 Starting Tasbih API Tests...")
        print(f"Testing against: {self.api_url}")
        print("=" * 50)

        # Test 1: API Root
        self.test_api_root()

        # Test 2: Create Tasbih
        success, tasbih_id = self.test_create_tasbih("TestCreator", 5)
        if not success or not tasbih_id:
            print("❌ Cannot continue tests without valid Tasbih ID")
            return False

        # Test 3: Get Tasbih
        success, tasbih_data = self.test_get_tasbih(tasbih_id)
        if not success:
            print("❌ Cannot continue tests without valid Tasbih data")
            return False

        # Verify Tasbih data structure
        expected_fields = ['id', 'goal', 'current_count', 'is_completed', 'created_by', 'participants']
        missing_fields = [field for field in expected_fields if field not in tasbih_data]
        if missing_fields:
            self.log_test("Tasbih Data Structure", False, f"Missing fields: {missing_fields}")
        else:
            self.log_test("Tasbih Data Structure", True, "All required fields present")

        # Test 4: Get non-existent Tasbih
        self.test_get_nonexistent_tasbih()

        # Test 5: Join Tasbih
        self.test_join_tasbih(tasbih_id, "TestParticipant1")

        # Test 6: Join Tasbih with duplicate name
        self.test_join_tasbih_duplicate(tasbih_id, "TestParticipant1")

        # Test 7: Join with another participant
        self.test_join_tasbih(tasbih_id, "TestParticipant2")

        # Test 8: Increment Tasbih multiple times to reach goal
        for i in range(5):  # Goal is 5, so this should complete it
            success, response = self.test_increment_tasbih(tasbih_id, "TestCreator")
            if success and response.get('is_completed'):
                print(f"🎉 Tasbih completed after {i+1} increments")
                break

        # Test 9: Try to increment completed Tasbih
        self.test_increment_completed_tasbih(tasbih_id, "TestCreator")

        # Test 10: Reset Tasbih
        self.test_reset_tasbih(tasbih_id)

        # Test 11: Verify reset worked
        success, reset_data = self.test_get_tasbih(tasbih_id)
        if success:
            if reset_data.get('current_count') == 0 and not reset_data.get('is_completed'):
                self.log_test("Reset Verification", True, "Tasbih properly reset")
            else:
                self.log_test("Reset Verification", False, f"Reset failed: count={reset_data.get('current_count')}, completed={reset_data.get('is_completed')}")

        # Test 12: Reset non-existent Tasbih
        self.test_reset_nonexistent_tasbih()

        # Test 13: Create Tasbih with invalid data
        self.run_test(
            "Create Tasbih (Invalid Goal)",
            "POST",
            "tasbih/create",
            422,  # Validation error
            data={"goal": -1, "created_by": "TestUser"}
        )

        # Test 14: Join non-existent Tasbih
        fake_id = str(uuid.uuid4())
        self.run_test(
            "Join Non-existent Tasbih",
            "POST",
            f"tasbih/{fake_id}/join",
            404,
            data={"participant_name": "TestUser"}
        )

        return True

    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 50)
        print("📊 TEST SUMMARY")
        print("=" * 50)
        print(f"Total Tests: {self.tests_run}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {self.tests_run - self.tests_passed}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run)*100:.1f}%")
        
        if self.tests_passed < self.tests_run:
            print("\n❌ FAILED TESTS:")
            for result in self.test_results:
                if not result['success']:
                    print(f"  - {result['test']}: {result['details']}")
        
        return self.tests_passed == self.tests_run

def main():
    tester = TasbihAPITester()
    
    try:
        success = tester.run_comprehensive_test()
        all_passed = tester.print_summary()
        
        return 0 if all_passed else 1
        
    except Exception as e:
        print(f"❌ Test suite failed with exception: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())