"""
Generate synthetic PII-laden test files in tests/testfiles/.
Produces 2 files per supported type: one English, one Hindi.
Each file contains at least 15 lines of realistic PII content.

Usage:
    python scripts/generate_test_files.py
"""
import os
import csv
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).parent.parent / "tests" / "testfiles"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# ── Content templates ──────────────────────────────────────────────────────────

EN_PROFILE = """\
Full Name: Priya Sharma
Date of Birth: 15 March 1990
Gender: Female
Email: priya.sharma@example.com
Phone: +91-9876543210
Alternate Phone: 9123456789
Address: 42 MG Road, Bengaluru, Karnataka 560001
Aadhar Number: 1234 5678 9012
PAN Number: ABCDE1234F
UPI ID: priya.sharma@upi
IFSC Code: HDFC0001234
Bank Account: 9876543210987654
Passport Number: L1234567
Voter ID: KA/01/2023/012345
GSTIN: 29ABCDE1234F1ZS
Employee ID: EMP-BLR-2024-001
LinkedIn: https://linkedin.com/in/priya-sharma
Emergency Contact: Raju Sharma, +91-9000000001
"""

EN_RECORD = """\
Transaction ID: TXN-20240401-88421
Date: 2024-04-01
Customer Name: Arjun Mehta
Customer Email: arjun.mehta@corp.in
Customer Phone: 9988776655
Aadhar: 9876 5432 1098
PAN: FGHIJ5678K
UPI: arjun.mehta@paytm
Bank Account: 1234567890123456
IFSC: ICIC0005678
Credit Card: 4111 1111 1111 1111
Expiry: 12/26
CVV: 123
Billing Address: 15 Nehru Place, New Delhi 110019
Shipping Address: 7 Park Street, Kolkata 700016
Order Total: INR 14,999
Product: MacBook Air M2
Invoice Number: INV-2024-00391
GSTIN: 07FGHIJ5678K1ZT
Notes: Customer requested gift wrapping.
"""

HI_PROFILE = """\
पूरा नाम: विकास कुमार
जन्म तिथि: 22 जनवरी 1985
लिंग: पुरुष
ईमेल: vikas.kumar@example.com
फोन: +91-9876123450
वैकल्पिक फोन: 9012345678
पता: 10 लाजपत नगर, नई दिल्ली 110024
आधार संख्या: 2345 6789 0123
पैन नंबर: PQRST9012U
UPI आईडी: vikas.kumar@upi
IFSC कोड: SBIN0002345
बैंक खाता: 5678901234567890
पासपोर्ट नंबर: M9876543
मतदाता पहचान पत्र: DL/02/2022/023456
GSTIN: 07PQRST9012U1ZU
कर्मचारी आईडी: EMP-DEL-2023-042
आपातकालीन संपर्क: सुनीता कुमार, +91-9001234567
नोट्स: कर्मचारी को दूसरे शहर स्थानांतरित किया गया।
"""

HI_RECORD = """\
लेनदेन आईडी: TXN-20240315-55123
तिथि: 15 मार्च 2024
ग्राहक का नाम: अनिता सिंह
ग्राहक ईमेल: anita.singh@mail.com
ग्राहक फोन: 9871234560
आधार: 3456 7890 1234
पैन: UVWXY3456V
UPI: anita.singh@phonepe
बैंक खाता: 7654321098765432
IFSC: PUNB0003456
डेबिट कार्ड: 5500 0000 0000 0004
एक्सपायरी: 09/27
बिलिंग पता: 99 सिविल लाइंस, इलाहाबाद 211001
डिलीवरी पता: 55 राजपुर रोड, देहरादून 248001
ऑर्डर राशि: ₹8,499
उत्पाद: Samsung Galaxy S24
इनवॉइस नंबर: INV-2024-00728
GSTIN: 09UVWXY3456V1ZV
नोट्स: ग्राहक ने एक्सप्रेस डिलीवरी का अनुरोध किया।
"""

EN_SUMMARY = """\
--- Q1 2024 Compliance Summary ---
Prepared by: Neha Patel (neha.patel@compliance.org)
Contact: +91-9090909090
Region: Maharashtra, India

1. Data Subject: Rohit Verma, DOB 05/07/1978
   Aadhar: 4567 8901 2345  PAN: LMNOP6789Q
   Incident Type: Unauthorised email access
   Reported via: rohit.verma@personal.net

2. Data Subject: Sonal Gupta, Employee ID EMP-MUM-2024-007
   Phone: 9800000001  Email: sonal.g@workplace.co.in
   Incident Type: PII found in unencrypted CSV export
   Bank Account: 2345678901234567  IFSC: AXIS0004567

3. Data Subject: Farhan Sheikh, Passport L7654321
   Address: 33 Hill Road, Mumbai 400050
   GSTIN: 27LMNOP6789Q1ZW
   UPI: farhan.sheikh@upi

Total incidents reviewed: 3
Action items pending: 2
Next review date: 2024-07-01
Signed: Neha Patel
"""

HI_SUMMARY = """\
--- Q1 2024 अनुपालन सारांश ---
तैयारकर्ता: रमेश यादव (ramesh.yadav@compliance.org)
संपर्क: +91-9191919191
क्षेत्र: उत्तर प्रदेश, भारत

1. डेटा विषय: कविता मिश्रा, जन्म तिथि 12/08/1982
   आधार: 5678 9012 3456  पैन: QRSTU7890R
   घटना प्रकार: अनधिकृत दस्तावेज़ डाउनलोड
   ईमेल: kavita.mishra@personal.net

2. डेटा विषय: संजय तिवारी, कर्मचारी आईडी EMP-LKO-2024-015
   फोन: 9700000002  ईमेल: sanjay.t@workplace.co.in
   घटना प्रकार: असुरक्षित ईमेल में PII
   बैंक खाता: 3456789012345678  IFSC: CANA0005678

3. डेटा विषय: नासरीन बानो, पासपोर्ट N5432109
   पता: 77 हजरतगंज, लखनऊ 226001
   GSTIN: 09QRSTU7890R1ZX
   UPI: nasreen.bano@upi

कुल समीक्षित घटनाएं: 3
लंबित कार्य: 2
अगली समीक्षा तिथि: 2024-07-01
हस्ताक्षर: रमेश यादव
"""

EN_CSV_ROWS = [
    ["id", "name", "email", "phone", "aadhar", "pan", "upi", "address", "bank_account", "ifsc", "gstin", "voter_id", "passport", "employee_id", "credit_card", "dob"],
    ["1", "Alice Johnson", "alice.johnson@example.com", "9876500001", "1111 2222 3333", "AAAAA1111A", "alice@upi", "12 Oak Lane, Pune 411001", "1111222233334444", "HDFC0001001", "27AAAAA1111A1ZA", "MH/01/2021/000001", "P1111111", "EMP-PUN-001", "4111111111111111", "1988-03-10"],
    ["2", "Bob Martinez", "bob.martinez@corp.com", "9876500002", "4444 5555 6666", "BBBBB2222B", "bob@upi", "34 Pine Ave, Hyderabad 500001", "2222333344445555", "ICIC0002002", "36BBBBB2222B1ZB", "TS/02/2021/000002", "Q2222222", "EMP-HYD-002", "5500000000000004", "1992-07-22"],
    ["3", "Carol White", "carol.white@email.com", "9876500003", "7777 8888 9999", "CCCCC3333C", "carol@upi", "56 Elm St, Chennai 600001", "3333444455556666", "SBIN0003003", "33CCCCC3333C1ZC", "TN/03/2021/000003", "R3333333", "EMP-CHE-003", "3782 8224 6310 005", "1995-11-05"],
    ["4", "David Lee", "david.lee@test.in", "9876500004", "0000 1111 2222", "DDDDD4444D", "david@upi", "78 Birch Rd, Ahmedabad 380001", "4444555566667777", "BARB0004004", "24DDDDD4444D1ZD", "GJ/04/2021/000004", "S4444444", "EMP-AMD-004", "6011111111111117", "1980-01-30"],
    ["5", "Eva Green", "eva.green@domain.org", "9876500005", "3333 4444 5555", "EEEEE5555E", "eva@upi", "90 Cedar Blvd, Jaipur 302001", "5555666677778888", "RBIS0005005", "08EEEEE5555E1ZE", "RJ/05/2021/000005", "T5555555", "EMP-JAI-005", "4000056655665556", "1997-06-18"],
    ["6", "Frank Brown", "frank.brown@sample.co", "9876500006", "6666 7777 8888", "FFFFF6666F", "frank@upi", "11 Maple Ct, Kolkata 700001", "6666777788889999", "UBIN0006006", "19FFFFF6666F1ZF", "WB/06/2021/000006", "U6666666", "EMP-KOL-006", "4111111111111111", "1985-09-12"],
    ["7", "Grace Kim", "grace.kim@webmail.net", "9876500007", "9999 0000 1111", "GGGGG7777G", "grace@upi", "22 Willow Way, Mumbai 400001", "7777888899990000", "IOBA0007007", "27GGGGG7777G1ZG", "MH/07/2021/000007", "V7777777", "EMP-MUM-007", "5555555555554444", "1990-04-25"],
    ["8", "Henry Patel", "henry.patel@mail.in", "9876500008", "2222 3333 4444", "HHHHH8888H", "henry@upi", "33 Spruce St, Delhi 110001", "8888999900001111", "PUNB0008008", "07HHHHH8888H1ZH", "DL/08/2021/000008", "W8888888", "EMP-DEL-008", "378282246310005", "1978-12-01"],
    ["9", "Iris Nair", "iris.nair@connect.com", "9876500009", "5555 6666 7777", "IIIII9999I", "iris@upi", "44 Hickory Ln, Bengaluru 560001", "9999000011112222", "KVGB0009009", "29IIIII9999I1ZI", "KA/09/2021/000009", "X9999999", "EMP-BLR-009", "6011000990139424", "1993-08-14"],
    ["10", "James Wilson", "james.wilson@biz.org", "9876500010", "8888 9999 0000", "JJJJJ0000J", "james@upi", "55 Aspen Dr, Lucknow 226001", "0000111122223333", "CANA0010010", "09JJJJJ0000J1ZJ", "UP/10/2021/000010", "Y0000000", "EMP-LKO-010", "4917484589897107", "1987-02-28"],
    ["11", "Karen Singh", "karen.singh@info.co", "9876500011", "1010 2020 3030", "KKKKK1010K", "karen@upi", "66 Poplar Ave, Surat 395001", "1010202030304040", "FDRL0011011", "24KKKKK1010K1ZK", "GJ/11/2021/000011", "Z1010101", "EMP-SUR-011", "5425233430109903", "1996-10-07"],
    ["12", "Liam O'Brien", "liam.obrien@net.in", "9876500012", "4040 5050 6060", "LLLLL2020L", "liam@upi", "77 Chestnut Blvd, Nagpur 440001", "4040505060607070", "BKID0012012", "27LLLLL2020L1ZL", "MH/12/2021/000012", "A2020202", "EMP-NGP-012", "4532015112830366", "1989-05-20"],
    ["13", "Meera Iyer", "meera.iyer@post.com", "9876500013", "7070 8080 9090", "MMMMM3030M", "meera@upi", "88 Magnolia Rd, Coimbatore 641001", "7070808090900101", "TMBL0013013", "33MMMMM3030M1ZM", "TN/13/2021/000013", "B3030303", "EMP-CBE-013", "4716161604553394", "1994-03-16"],
    ["14", "Nikhil Joshi", "nikhil.joshi@webmail.in", "9876500014", "0101 1212 2323", "NNNNN4040N", "nikhil@upi", "99 Juniper St, Vadodara 390001", "0101121223233434", "ORBC0014014", "24NNNNN4040N1ZN", "GJ/14/2021/000014", "C4040404", "EMP-VAD-014", "4929420213599951", "1991-11-11"],
    ["15", "Olivia Thomas", "olivia.thomas@example.org", "9876500015", "3434 4545 5656", "OOOOO5050O", "olivia@upi", "100 Hackberry Ln, Bhopal 462001", "3434454556567676", "HDFC0015015", "23OOOOO5050O1ZO", "MP/15/2021/000015", "D5050505", "EMP-BHO-015", "5425233430109903", "1983-07-04"],
]

HI_CSV_ROWS = [
    ["क्रमांक", "नाम", "ईमेल", "फोन", "आधार", "पैन", "UPI", "पता", "बैंक खाता", "IFSC", "GSTIN", "मतदाता आईडी", "पासपोर्ट", "कर्मचारी आईडी", "क्रेडिट कार्ड", "जन्म तिथि"],
    ["1", "अमित शर्मा", "amit.sharma@example.com", "9812300001", "1212 3434 5656", "AAAAA1212A", "amit@upi", "1 गांधी नगर, जयपुर 302001", "1212343456567878", "HDFC0001100", "08AAAAA1212A1ZA", "RJ/01/2020/000100", "E1212121", "EMP-JAI-100", "4111111111111111", "1986-02-14"],
    ["2", "बीना गुप्ता", "beena.gupta@mail.com", "9812300002", "3434 5656 7878", "BBBBB2323B", "beena@upi", "2 नेहरू मार्ग, लखनऊ 226001", "3434565678789090", "CANA0002200", "09BBBBB2323B1ZB", "UP/02/2020/000200", "F2323232", "EMP-LKO-200", "5500000000000004", "1990-05-20"],
    ["3", "चंदन कुमार", "chandan.kumar@web.in", "9812300003", "5656 7878 9090", "CCCCC3434C", "chandan@upi", "3 राजभवन रोड, पटना 800001", "5656787890901212", "SBIN0003300", "10CCCCC3434C1ZC", "BR/03/2020/000300", "G3434343", "EMP-PAT-300", "3782 8224 6310 005", "1993-08-30"],
    ["4", "दीपा मेहता", "deepa.mehta@domain.org", "9812300004", "7878 9090 1212", "DDDDD4545D", "deepa@upi", "4 सिविल लाइंस, नागपुर 440001", "7878909012123434", "BKID0004400", "27DDDDD4545D1ZD", "MH/04/2020/000400", "H4545454", "EMP-NGP-400", "6011111111111117", "1988-12-05"],
    ["5", "ईशान यादव", "eshan.yadav@net.co", "9812300005", "9090 1212 3434", "EEEEE5656E", "eshan@upi", "5 अशोक मार्ग, रांची 834001", "9090121234345656", "UTBI0005500", "20EEEEE5656E1ZE", "JH/05/2020/000500", "I5656565", "EMP-RCH-500", "4000056655665556", "1995-03-22"],
    ["6", "फातिमा खान", "fatima.khan@post.com", "9812300006", "1313 2424 3535", "FFFFF6767F", "fatima@upi", "6 मजलिस पार्क, हैदराबाद 500001", "1313242435354646", "ICIC0006600", "36FFFFF6767F1ZF", "TS/06/2020/000600", "J6767676", "EMP-HYD-600", "5555555555554444", "1984-09-18"],
    ["7", "गौरव पांडे", "gaurav.pandey@info.in", "9812300007", "2424 3535 4646", "GGGGG7878G", "gaurav@upi", "7 वीआईपी रोड, वाराणसी 221001", "2424353546465757", "PUNB0007700", "09GGGGG7878G1ZG", "UP/07/2020/000700", "K7878787", "EMP-VNS-700", "378282246310005", "1991-06-11"],
    ["8", "हेमा राव", "hema.rao@connect.com", "9812300008", "3535 4646 5757", "HHHHH8989H", "hema@upi", "8 अन्ना सलाई, चेन्नई 600002", "3535464657576868", "TMBL0008800", "33HHHHH8989H1ZH", "TN/08/2020/000800", "L8989898", "EMP-CHE-800", "6011000990139424", "1997-01-28"],
    ["9", "इंद्र मिश्रा", "indra.mishra@biz.org", "9812300009", "4646 5757 6868", "IIIII9090I", "indra@upi", "9 इंदिरा भवन, भोपाल 462001", "4646575768687979", "IOBA0009900", "23IIIII9090I1ZI", "MP/09/2020/000900", "M9090909", "EMP-BHO-900", "4917484589897107", "1982-04-03"],
    ["10", "जया श्रीवास्तव", "jaya.srivastav@sample.co", "9812300010", "5757 6868 7979", "JJJJJ0101J", "jaya@upi", "10 सेक्टर 5, भिलाई 490001", "5757686879798080", "KVGB0010010", "22JJJJJ0101J1ZJ", "CG/10/2020/001000", "N0101010", "EMP-BLI-010", "5425233430109903", "1989-11-15"],
    ["11", "कमल तिवारी", "kamal.tiwari@mail.in", "9812300011", "6868 7979 8080", "KKKKK1111K", "kamal@upi", "11 पाल रोड, अहमदाबाद 380001", "6868797980808181", "BARB0011110", "24KKKKK1111K1ZK", "GJ/11/2020/001100", "O1111111", "EMP-AMD-110", "4532015112830366", "1994-07-07"],
    ["12", "लता देवी", "lata.devi@webmail.net", "9812300012", "7979 8080 9191", "LLLLL2222L", "lata@upi", "12 हाउसिंग बोर्ड, देहरादून 248001", "7979808091910202", "UBIN0012120", "05LLLLL2222L1ZL", "UK/12/2020/001200", "P2222222", "EMP-DDN-120", "4716161604553394", "1987-09-25"],
    ["13", "मनोज नायर", "manoj.nair@example.org", "9812300013", "8080 9191 0202", "MMMMM3333M", "manoj@upi", "13 वेलिंगटन आइलैंड, कोच्चि 682001", "8080919102020313", "KVGB0013130", "32MMMMM3333M1ZM", "KL/13/2020/001300", "Q3333333", "EMP-KCH-130", "4929420213599951", "1992-02-19"],
    ["14", "नीलम बजाज", "neelam.bajaj@corp.in", "9812300014", "9191 0202 1313", "NNNNN4444N", "neelam@upi", "14 सेंट्रल एवेन्यू, नागपुर 440001", "9191020213130404", "BKID0014140", "27NNNNN4444N1ZN", "MH/14/2020/001400", "R4444444", "EMP-NGP-140", "5425233430109903", "1996-12-31"],
    ["15", "ओम प्रकाश", "om.prakash@info.co", "9812300015", "0202 1313 4545", "OOOOO5555O", "om@upi", "15 मॉडल टाउन, लुधियाना 141001", "0202131345455656", "PUNB0015150", "03OOOOO5555O1ZO", "PB/15/2020/001500", "S5555555", "EMP-LDH-150", "4916338506082832", "1985-06-08"],
]

EN_JSON = {
    "report_id": "RPT-2024-001",
    "generated_by": "Compliance Team",
    "contact_email": "compliance@privatrace.in",
    "contact_phone": "+91-9900112233",
    "subjects": [
        {
            "id": 1, "name": "Siddharth Rao", "dob": "1980-05-10",
            "email": "siddharth.rao@example.com", "phone": "9811100001",
            "aadhar": "1122 3344 5566", "pan": "SIDRA1234X",
            "upi": "siddharth@upi", "bank_account": "1122334455667788",
            "ifsc": "HDFC0001050", "gstin": "29SIDRA1234X1ZS",
            "address": "101 Residency Road, Bengaluru 560025",
            "passport": "A9988776", "voter_id": "KA/05/2022/099001",
            "employee_id": "EMP-BLR-2024-050",
        },
        {
            "id": 2, "name": "Tanvi Kulkarni", "dob": "1993-09-22",
            "email": "tanvi.kulkarni@mail.in", "phone": "9811100002",
            "aadhar": "7788 9900 1122", "pan": "TANKU5678Y",
            "upi": "tanvi@upi", "bank_account": "7788990011223344",
            "ifsc": "SBIN0002050", "gstin": "27TANKU5678Y1ZT",
            "address": "202 Shivaji Nagar, Pune 411005",
            "passport": "B8877665", "voter_id": "MH/09/2022/099002",
            "employee_id": "EMP-PUN-2024-051",
        },
        {
            "id": 3, "name": "Uday Bose", "dob": "1977-12-30",
            "email": "uday.bose@domain.org", "phone": "9811100003",
            "aadhar": "3344 5566 7788", "pan": "UDAYB9012Z",
            "upi": "uday@upi", "bank_account": "3344556677889900",
            "ifsc": "UBIN0003050", "gstin": "19UDAYB9012Z1ZU",
            "address": "303 Park Street, Kolkata 700016",
            "passport": "C7766554", "voter_id": "WB/12/2022/099003",
            "employee_id": "EMP-KOL-2024-052",
        },
        {
            "id": 4, "name": "Vaishali Chopra", "dob": "1988-03-14",
            "email": "vaishali.chopra@net.co", "phone": "9811100004",
            "aadhar": "5566 7788 9900", "pan": "VAICH3456A",
            "upi": "vaishali@upi", "bank_account": "5566778899001122",
            "ifsc": "ICIC0004050", "gstin": "07VAICH3456A1ZV",
            "address": "404 Connaught Place, New Delhi 110001",
            "passport": "D6655443", "voter_id": "DL/03/2022/099004",
            "employee_id": "EMP-DEL-2024-053",
        },
        {
            "id": 5, "name": "Wasim Aktar", "dob": "1995-07-04",
            "email": "wasim.aktar@corp.in", "phone": "9811100005",
            "aadhar": "9900 1122 3344", "pan": "WASAK7890B",
            "upi": "wasim@upi", "bank_account": "9900112233445566",
            "ifsc": "BARB0005050", "gstin": "24WASAK7890B1ZW",
            "address": "505 Relief Road, Ahmedabad 380001",
            "passport": "E5544332", "voter_id": "GJ/07/2022/099005",
            "employee_id": "EMP-AMD-2024-054",
        },
    ]
}

HI_JSON = {
    "रिपोर्ट_आईडी": "RPT-HI-2024-001",
    "निर्मित_द्वारा": "अनुपालन दल",
    "संपर्क_ईमेल": "compliance@privatrace.in",
    "संपर्क_फोन": "+91-9900223344",
    "विषय": [
        {
            "क्रमांक": 1, "नाम": "योगेश पाटिल", "जन्म_तिथि": "1983-04-17",
            "ईमेल": "yogesh.patil@example.com", "फोन": "9822200001",
            "आधार": "2233 4455 6677", "पैन": "YOGPA2345C",
            "UPI": "yogesh@upi", "बैंक_खाता": "2233445566778899",
            "IFSC": "HDFC0001500", "GSTIN": "27YOGPA2345C1ZY",
            "पता": "11 शिवाजी पार्क, मुंबई 400028",
            "पासपोर्ट": "F4433221", "मतदाता_आईडी": "MH/04/2023/100001",
            "कर्मचारी_आईडी": "EMP-MUM-2024-100",
        },
        {
            "क्रमांक": 2, "नाम": "ज़ैनब अंसारी", "जन्म_तिथि": "1990-08-05",
            "ईमेल": "zainab.ansari@mail.in", "फोन": "9822200002",
            "आधार": "4455 6677 8899", "पैन": "ZAINA3456D",
            "UPI": "zainab@upi", "बैंक_खाता": "4455667788990011",
            "IFSC": "SBIN0002500", "GSTIN": "36ZAINA3456D1ZZ",
            "पता": "22 बंजारा हिल्स, हैदराबाद 500034",
            "पासपोर्ट": "G3322110", "मतदाता_आईडी": "TS/08/2023/100002",
            "कर्मचारी_आईडी": "EMP-HYD-2024-101",
        },
        {
            "क्रमांक": 3, "नाम": "अर्चना शुक्ला", "जन्म_तिथि": "1978-01-20",
            "ईमेल": "archana.shukla@domain.in", "फोन": "9822200003",
            "आधार": "6677 8899 0011", "पैन": "ARCSH4567E",
            "UPI": "archana@upi", "बैंक_खाता": "6677889900112233",
            "IFSC": "UBIN0003500", "GSTIN": "09ARCSH4567E1ZA",
            "पता": "33 विधान सभा मार्ग, लखनऊ 226001",
            "पासपोर्ट": "H2211009", "मतदाता_आईडी": "UP/01/2023/100003",
            "कर्मचारी_आईडी": "EMP-LKO-2024-102",
        },
        {
            "क्रमांक": 4, "नाम": "बलवंत राठौड़", "जन्म_तिथि": "1965-06-30",
            "ईमेल": "balwant.rathod@net.co", "फोन": "9822200004",
            "आधार": "8899 0011 2233", "पैन": "BALRA5678F",
            "UPI": "balwant@upi", "बैंक_खाता": "8899001122334455",
            "IFSC": "FDRL0004500", "GSTIN": "08BALRA5678F1ZB",
            "पता": "44 एम आई रोड, जयपुर 302001",
            "पासपोर्ट": "I1100998", "मतदाता_आईडी": "RJ/06/2023/100004",
            "कर्मचारी_आईडी": "EMP-JAI-2024-103",
        },
        {
            "क्रमांक": 5, "नाम": "चेतना दास", "जन्म_तिथि": "1997-10-15",
            "ईमेल": "chetna.das@corp.in", "फोन": "9822200005",
            "आधार": "0011 2233 4455", "पैन": "CHEDA6789G",
            "UPI": "chetna@upi", "बैंक_खाता": "0011223344556677",
            "IFSC": "IOBA0005500", "GSTIN": "19CHEDA6789G1ZC",
            "पता": "55 राजभवन रोड, भुवनेश्वर 751001",
            "पासपोर्ट": "J0099887", "मतदाता_आईडी": "OR/10/2023/100005",
            "कर्मचारी_आईडी": "EMP-BHU-2024-104",
        },
    ]
}


# ── Image generator ────────────────────────────────────────────────────────────

def make_image(path: Path, lines: list[str], bg: tuple = (20, 20, 40)):
    """Render text lines onto an image and save as PNG."""
    width, height = 900, 600
    img = Image.new("RGB", (width, height), color=bg)
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    y = 20
    for line in lines:
        draw.text((20, y), line, fill=(220, 220, 220), font=font)
        y += 34
    img.save(path, "PNG")


EN_IMAGE_LINES = [
    "== Employee Identification Card ==",
    "Name       : Christopher Evans",
    "DOB        : 1982-11-20",
    "Employee ID: EMP-NYC-2023-777",
    "Email      : c.evans@company.com",
    "Phone      : +1-9876540001",
    "Aadhar     : 1357 2468 3579",
    "PAN        : CHRSE1357Y",
    "UPI        : c.evans@upi",
    "IFSC       : HDFC0001777",
    "Bank Acct  : 1357246813572468",
    "GSTIN      : 27CHRSE1357Y1ZC",
    "Passport   : K1357246",
    "Voter ID   : MH/11/2023/777001",
    "Address    : 777 Broadway, Mumbai 400001",
    "Dept       : Engineering",
    "Manager    : Diana Prince (d.prince@company.com)",
]

HI_IMAGE_LINES = [
    "== कर्मचारी पहचान पत्र ==",
    "नाम        : देवेंद्र चौधरी",
    "जन्म तिथि : 1975-07-15",
    "कर्मचारी आईडी: EMP-DEL-2023-888",
    "ईमेल       : devendra.c@company.in",
    "फोन        : +91-9876540002",
    "आधार       : 2468 1357 9753",
    "पैन नंबर   : DEVCH2468Z",
    "UPI        : devendra@upi",
    "IFSC       : SBIN0002888",
    "बैंक खाता  : 2468135797531357",
    "GSTIN      : 07DEVCH2468Z1ZD",
    "पासपोर्ट  : L2468135",
    "मतदाता आईडी: DL/07/2023/888001",
    "पता        : 888 कनॉट प्लेस, नई दिल्ली 110001",
    "विभाग      : वित्त",
    "प्रबंधक    : गीता वर्मा (geeta.v@company.in)",
]


# ── Write helpers ──────────────────────────────────────────────────────────────

def write_txt(path: Path, content: str):
    path.write_text(content, encoding="utf-8")

def write_md(path: Path, content: str):
    path.write_text(content, encoding="utf-8")

def write_csv(path: Path, rows: list[list]):
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)

def write_json(path: Path, data: dict):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def write_docx(path: Path, lines: list[str]):
    from docx import Document
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    doc.save(path)

def write_pptx(path: Path, lines: list[str]):
    from pptx import Presentation as PPTXPres
    from pptx.util import Inches, Pt
    prs = PPTXPres()
    layout = prs.slide_layouts[1]
    slide = prs.slides.add_slide(layout)
    tf = slide.placeholders[1].text_frame
    tf.text = lines[0]
    for line in lines[1:]:
        tf.add_paragraph().text = line
    prs.save(path)

def write_xlsx(path: Path, rows: list[list]):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    for row in rows:
        ws.append(row)
    wb.save(path)

def write_html(path: Path, lines: list[str]):
    rows = "".join(f"  <tr><td>{l}</td></tr>\n" for l in lines)
    html = f"<!DOCTYPE html>\n<html><body>\n<table>\n{rows}</table>\n</body></html>\n"
    path.write_text(html, encoding="utf-8")


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    files_created = []

    # .txt
    write_txt(OUT_DIR / "profile_en.txt", EN_PROFILE)
    write_txt(OUT_DIR / "profile_hi.txt", HI_PROFILE)
    files_created += ["profile_en.txt", "profile_hi.txt"]

    # .md
    write_md(OUT_DIR / "summary_en.md", EN_SUMMARY)
    write_md(OUT_DIR / "summary_hi.md", HI_SUMMARY)
    files_created += ["summary_en.md", "summary_hi.md"]

    # .csv
    write_csv(OUT_DIR / "contacts_en.csv", EN_CSV_ROWS)
    write_csv(OUT_DIR / "contacts_hi.csv", HI_CSV_ROWS)
    files_created += ["contacts_en.csv", "contacts_hi.csv"]

    # .json
    write_json(OUT_DIR / "record_en.json", EN_JSON)
    write_json(OUT_DIR / "record_hi.json", HI_JSON)
    files_created += ["record_en.json", "record_hi.json"]

    # .html
    write_html(OUT_DIR / "vendor_en.html", EN_PROFILE.strip().splitlines())
    write_html(OUT_DIR / "vendor_hi.html", HI_PROFILE.strip().splitlines())
    files_created += ["vendor_en.html", "vendor_hi.html"]

    # .docx
    write_docx(OUT_DIR / "report_en.docx", EN_RECORD.strip().splitlines())
    write_docx(OUT_DIR / "report_hi.docx", HI_RECORD.strip().splitlines())
    files_created += ["report_en.docx", "report_hi.docx"]

    # .pptx
    write_pptx(OUT_DIR / "slides_en.pptx", EN_SUMMARY.strip().splitlines())
    write_pptx(OUT_DIR / "slides_hi.pptx", HI_SUMMARY.strip().splitlines())
    files_created += ["slides_en.pptx", "slides_hi.pptx"]

    # .xlsx
    write_xlsx(OUT_DIR / "sheet_en.xlsx", EN_CSV_ROWS)
    write_xlsx(OUT_DIR / "sheet_hi.xlsx", HI_CSV_ROWS)
    files_created += ["sheet_en.xlsx", "sheet_hi.xlsx"]

    # .png (images)
    make_image(OUT_DIR / "id_card_en.png", EN_IMAGE_LINES)
    make_image(OUT_DIR / "id_card_hi.png", HI_IMAGE_LINES, bg=(30, 10, 40))
    files_created += ["id_card_en.png", "id_card_hi.png"]

    print(f"Generated {len(files_created)} test files in: {OUT_DIR}")
    for f in files_created:
        print(f"  {f}")


if __name__ == "__main__":
    main()
