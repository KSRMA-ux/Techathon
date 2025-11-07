#!/usr/bin/env python3
"""
Enhanced Agentic AI Prototype (Console)
Features:
 - Master Agent + Worker Agents (Sales, Verification, Underwriting, Sanction)
 - Offer Mart simulation, prospect handling
 - Salary-slip upload simulation
 - EMI calculation using Decimal for accuracy
 - Transaction logging to loans_log.json (UTF-8 safe)
"""

import json
import time
import uuid
import os
from decimal import Decimal, getcontext, ROUND_HALF_UP
from datetime import datetime
import random

# ------------------------------
# Precision setup for money calculations
# ------------------------------
getcontext().prec = 28
getcontext().rounding = ROUND_HALF_UP

# ------------------------------
# Dummy data for existing customers (synthetic)
# ------------------------------
customers = {
    "C101": {"name": "Kavya N", "city": "Hyderabad", "credit_score": 750, "preapproved_limit": Decimal("250000"), "kyc_verified": True, "salary": Decimal("60000")},
    "C102": {"name": "Rohit S", "city": "Delhi", "credit_score": 680, "preapproved_limit": Decimal("300000"), "kyc_verified": True, "salary": Decimal("50000")},
    "C103": {"name": "Ananya P", "city": "Mumbai", "credit_score": 810, "preapproved_limit": Decimal("400000"), "kyc_verified": False, "salary": Decimal("80000")},
}

LOG_FILE = "loans_log.json"

# ------------------------------
# Utility functions
# ------------------------------
def save_log(record):
    logs = []
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                logs = json.load(f)
        except Exception:
            logs = []
    logs.append(record)
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(logs, f, default=str, indent=2, ensure_ascii=False)

def pretty_wait(msg="Processing", secs=0.7):
    print(msg + "...")
    time.sleep(secs)

def calculate_emi(principal, annual_rate_percent, years):
    months = years * 12
    if months == 0:
        return Decimal("0.00")
    monthly_rate = (annual_rate_percent / Decimal("100")) / Decimal("12")
    one = Decimal("1")
    factor = (one + monthly_rate) ** months
    numerator = principal * monthly_rate * factor
    denominator = factor - one
    emi = numerator / denominator if denominator != 0 else principal / months
    return emi.quantize(Decimal("0.01"))

# ------------------------------
# Mock APIs
# ------------------------------
def fetch_offers(customer=None):
    base_offers = [
        {"offer_id": "O1", "limit": Decimal("200000"), "rate": Decimal("11.0")},
        {"offer_id": "O2", "limit": Decimal("300000"), "rate": Decimal("10.5")},
        {"offer_id": "O3", "limit": Decimal("500000"), "rate": Decimal("12.0")},
    ]
    if customer:
        cap = customer.get("preapproved_limit", Decimal("0"))
        base_offers.sort(key=lambda o: abs(o["limit"] - cap))
    return base_offers

def fetch_credit_score(customer):
    return customer.get("credit_score", random.randint(650, 820))

# ------------------------------
# Worker Agents
# ------------------------------
class SalesAgent:
    def discuss_loan(self, customer):
        pretty_wait("[Sales Agent] Let me understand your loan needs", 0.5)
        offers = fetch_offers(customer)
        print("\n[Sales Agent] Current offers from Offer Mart:")
        for o in offers:
            print(f"  {o['offer_id']}: Limit ₹{o['limit']:,} @ {o['rate']}% p.a.")
        while True:
            try:
                amount = Decimal(input("\nEnter desired loan amount (in ₹): ").strip().replace(",", ""))
                tenure = int(input("Enter tenure (in years): ").strip())
                if amount <= 0 or tenure <= 0:
                    print("Please enter valid positive numbers.")
                    continue
                break
            except Exception:
                print("Invalid input — try again.")
        print(f"[Sales Agent] Noted: ₹{amount:,} for {tenure} years.")
        choice = input("Would you like to select a matching offer? (y/n): ").strip().lower()
        chosen_offer = None
        if choice == 'y':
            sel = input("Enter Offer ID (e.g., O1): ").strip().upper()
            for o in offers:
                if o["offer_id"] == sel:
                    chosen_offer = o
                    print(f"[Sales Agent] Offer selected: ₹{o['limit']:,} @ {o['rate']}%")
                    break
        return amount, tenure, chosen_offer

class VerificationAgent:
    def verify_kyc(self, customer):
        pretty_wait("\n[Verification Agent] Verifying KYC details", 0.8)
        if customer.get("kyc_verified"):
            print("[Verification Agent] ✅ KYC Verified successfully.")
            return True
        for attempt in range(2):
            print("[Verification Agent] ⚠️ KYC not found.")
            choice = input("Upload KYC now? (type 'upload' or 'skip'): ").strip().lower()
            if choice == "upload":
                _ = input("Enter dummy filename to simulate KYC upload: ").strip()
                pretty_wait("Uploading and verifying", 0.8)
                customer["kyc_verified"] = True
                print("[Verification Agent] ✅ KYC verified after upload.")
                return True
            elif choice == "skip":
                print("Skipping KYC upload.")
        return False

class UnderwritingAgent:
    def evaluate_loan(self, customer, amount, tenure, chosen_offer=None):
        pretty_wait("\n[Underwriting Agent] Running eligibility checks", 0.8)
        score = fetch_credit_score(customer)
        preapproved = customer.get("preapproved_limit", Decimal("0"))
        salary = customer.get("salary") or Decimal(input("Enter your monthly salary: ").strip())
        rate = Decimal(str(chosen_offer["rate"])) if chosen_offer else Decimal("10.5")
        emi = calculate_emi(amount, rate, tenure)
        print(f"[Underwriting Agent] Credit Score: {score}")
        print(f"[Underwriting Agent] Pre-approved Limit: ₹{preapproved:,}")
        print(f"[Underwriting Agent] Estimated EMI: ₹{emi:,} per month")

        if score < 700:
            print("[Underwriting Agent] ❌ Rejected: Credit score too low.")
            return False, {"reason": "low_credit_score", "emi": str(emi)}
        elif amount <= preapproved:
            print("[Underwriting Agent] ✅ Approved instantly (within pre-approved limit).")
            return True, {"reason": "within_preapproved", "emi": str(emi), "rate": str(rate)}
        elif amount <= 2 * preapproved:
            if emi <= (salary * Decimal("0.5")):
                print("[Underwriting Agent] ✅ Approved after salary verification.")
                return True, {"reason": "approved_after_salary", "emi": str(emi), "rate": str(rate)}
            else:
                print("[Underwriting Agent] ❌ Rejected: EMI exceeds 50% of salary.")
                return False, {"reason": "emi_exceeds_half_salary", "emi": str(emi)}
        else:
            print("[Underwriting Agent] ❌ Rejected: Loan amount exceeds allowed range.")
            return False, {"reason": "amount_exceeds_limit", "emi": str(emi)}

class SanctionLetterGenerator:
    def generate_letter(self, loan_record):
        pretty_wait("\n[Sanction Letter Generator] Generating PDF (simulated)", 0.7)
        filename = f"sanction_{loan_record['loan_id']}.txt"
        # ✅ Fix: use UTF-8 encoding to avoid 'charmap' error
        with open(filename, "w", encoding="utf-8") as f:
            f.write("TATA CAPITAL - PERSONAL LOAN SANCTION\n")
            f.write("-----------------------------------------\n")
            f.write(f"Loan ID: {loan_record['loan_id']}\n")
            f.write(f"Name: {loan_record['customer_name']}\n")
            f.write(f"Loan Amount: ₹{loan_record['amount']}\n")
            f.write(f"Tenure (years): {loan_record['tenure']}\n")
            f.write(f"Interest Rate: {loan_record['rate']}% p.a.\n")
            f.write(f"EMI: ₹{loan_record['emi']} per month\n")
            f.write(f"Sanctioned On: {loan_record['timestamp']}\n")
            f.write("-----------------------------------------\n")
            f.write("This is a simulated sanction letter for demo purposes.\n")
        print(f"[Sanction Letter Generator] ✅ Sanction letter saved: {filename}")
        print(f"[System] Emailing sanction letter to customer (simulated).")
        return filename

# ------------------------------
# Master Agent (Main Orchestrator)
# ------------------------------
class MasterAgent:
    def start_conversation(self):
        print("👋 Welcome to Tata Capital Smart Loan Assistant (Enhanced Demo)!")
        cid = input("Enter your Customer ID (C101/C102/C103) or type 'new' for a new user: ").strip()
        if cid.lower() == "new":
            name = input("Enter your full name: ").strip()
            city = input("Enter your city: ").strip()
            record = {
                "name": name,
                "city": city,
                "credit_score": random.randint(660, 800),
                "preapproved_limit": Decimal(random.choice(["150000", "250000", "350000"])),
                "kyc_verified": False,
                "salary": None,
            }
            cid = "P" + str(uuid.uuid4())[:8]
            customers[cid] = record
            print(f"[Master Agent] Prospect created with temporary ID: {cid}")
            customer = record
        else:
            customer = customers.get(cid)
            if not customer:
                print("❌ Invalid Customer ID.")
                return

        print(f"\n[Master Agent] Hello {customer['name']} from {customer['city']}!")

        # Sales
        sales = SalesAgent()
        amount, tenure, chosen_offer = sales.discuss_loan(customer)

        # Verification
        verify = VerificationAgent()
        if not verify.verify_kyc(customer):
            print("[Master Agent] KYC incomplete — cannot proceed.")
            return

        # Underwriting
        underwriter = UnderwritingAgent()
        eligible, details = underwriter.evaluate_loan(customer, amount, tenure, chosen_offer)

        loan_id = "L" + str(uuid.uuid4())[:8]
        timestamp = datetime.now().isoformat()
        rate_used = details.get("rate") or (str(chosen_offer["rate"]) if chosen_offer else "10.5")
        emi = calculate_emi(amount, Decimal(rate_used), tenure)

        loan_record = {
            "loan_id": loan_id,
            "customer_id": cid,
            "customer_name": customer["name"],
            "amount": str(amount),
            "tenure": tenure,
            "rate": str(rate_used),
            "emi": str(emi),
            "eligible": eligible,
            "uw_details": details,
            "timestamp": timestamp,
        }

        # Sanction letter or rejection
        if eligible:
            sanctioner = SanctionLetterGenerator()
            filename = sanctioner.generate_letter(loan_record)
            loan_record["sanction_file"] = filename
            print(f"\n[Master Agent] 🎉 Congratulations — your loan is approved! Loan ID: {loan_id}")
        else:
            print("\n[Master Agent] ❌ Sorry — your loan application was rejected.")
            print("Reason:", details.get("reason"))

        save_log(loan_record)
        print("[Master Agent] ✅ Session logged successfully.")
        print("[Master Agent] Thank you for using Tata Capital Smart Loan Assistant!\n")

# ------------------------------
# Runner
# ------------------------------
if __name__ == "__main__":
    while True:
        MasterAgent().start_conversation()
        again = input("Do you want to run another demo? (y/n): ").strip().lower()
        if again != "y":
            print("Goodbye! 👋")
            break
