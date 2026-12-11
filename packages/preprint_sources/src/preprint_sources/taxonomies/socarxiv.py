"""
SocArXiv taxonomy - nested tree structure

Some papers stop at a parent subject, with nothing below it, so each parent
gets a (general) leaf, valued with the parent's id, to make the parent selectable.
label_for names a parent by that leaf, so "Sociology (general)" reads the same in
the picker, on profiles and on recommendations.

Values are OSF subject ids, because the profile form splits on commas and some
labels contain one ("Crime, Law, and Deviance").

Fetched on 2026-12-05 from api.osf.io/v2/providers/preprints/socarxiv/subjects/,
with each parent's children in the order filter[parent] returns ("Other ..." last).
"""

from typing import Dict, List

# Nested tree used by the JavaScript category picker
SOCARXIV_CATEGORY_TREE: List[Dict] = [
    {
        "label": "Education",
        "value": "5a8c80f6c698300375c76d4e",
        "children": [
            {"label": "Education (general)", "value": "5a8c80f6c698300375c76d4e"},
            {"label": "Adult and Continuing Education", "value": "5a8c80f6c698300375c76d56"},
            {"label": "Art Education", "value": "5a8c80f6c698300375c76d58"},
            {
                "label": "Bilingual, Multilingual, and Multicultural Education",
                "value": "5a8c80f7c698300375c76d66",
            },
            {"label": "Community College Leadership", "value": "5a8c80f6c698300375c76d5b"},
            {"label": "Curriculum and Instruction", "value": "5a8c80f7c698300375c76d63"},
            {"label": "Curriculum and Social Inquiry", "value": "5a8c80f7c698300375c76d6d"},
            {
                "label": "Disability and Equity in Education",
                "value": "5a8c80f7c698300375c76d6a",
                "children": [
                    {
                        "label": "Disability and Equity in Education (general)",
                        "value": "5a8c80f7c698300375c76d6a",
                    },
                    {"label": "Accessibility", "value": "5a8c80f7c698300375c76d6c"},
                    {"label": "Gender Equity in Education", "value": "5a8c80f7c698300375c76d6b"},
                ],
            },
            {"label": "Early Childhood Education", "value": "5a8c80f6c698300375c76d55"},
            {
                "label": "Educational Administration and Supervision",
                "value": "5a8c80f7c698300375c76d71",
                "children": [
                    {
                        "label": "Educational Administration and Supervision (general)",
                        "value": "5a8c80f7c698300375c76d71",
                    },
                    {
                        "label": "Adult and Continuing Education Administration",
                        "value": "5a8c80f7c698300375c76d74",
                    },
                    {
                        "label": "Community College Education Administration",
                        "value": "5a8c80f7c698300375c76d77",
                    },
                    {
                        "label": "Elementary and Middle and Secondary Education Administration",
                        "value": "5a8c80f7c698300375c76d75",
                    },
                    {
                        "label": "Higher Education Administration",
                        "value": "5a8c80f7c698300375c76d73",
                    },
                    {
                        "label": "Special Education Administration",
                        "value": "5a8c80f7c698300375c76d72",
                    },
                    {"label": "Urban Education", "value": "5a8c80f7c698300375c76d76"},
                    {
                        "label": "Other Educational Administration and Supervision",
                        "value": "5a8c80f7c698300375c76d78",
                    },
                ],
            },
            {
                "label": "Educational Assessment, Evaluation, and Research",
                "value": "5a8c80f6c698300375c76d59",
            },
            {"label": "Educational Leadership", "value": "5a8c80f7c698300375c76d68"},
            {"label": "Educational Methods", "value": "5a8c80f7c698300375c76d70"},
            {"label": "Educational Psychology", "value": "5a8c80f7c698300375c76d6f"},
            {"label": "Education Economics", "value": "5a8c80f7c698300375c76d79"},
            {"label": "Elementary Education", "value": "5a8c80f6c698300375c76d54"},
            {"label": "Gifted Education", "value": "5a8c80f6c698300375c76d57"},
            {"label": "Health and Physical Education", "value": "5a8c80f6c698300375c76d60"},
            {
                "label": "Higher Education",
                "value": "5a8c80f6c698300375c76d5c",
                "children": [
                    {"label": "Higher Education (general)", "value": "5a8c80f6c698300375c76d5c"},
                    {
                        "label": "Scholarship of Teaching and Learning",
                        "value": "5a8c80f6c698300375c76d5e",
                    },
                    {"label": "University Extension", "value": "5a8c80f6c698300375c76d5d"},
                ],
            },
            {"label": "Home Economics", "value": "5a8c80f7c698300375c76d67"},
            {"label": "Humane Education", "value": "5a8c80f7c698300375c76d61"},
            {"label": "Indigenous Education", "value": "5a8c80f6c698300375c76d53"},
            {"label": "Instructional Media Design", "value": "5a8c80f7c698300375c76d83"},
            {
                "label": "International and Comparative Education",
                "value": "5a8c80f6c698300375c76d5f",
            },
            {"label": "Language and Literacy Education", "value": "5a8c80f6c698300375c76d52"},
            {"label": "Liberal Studies", "value": "5a8c80f7c698300375c76d6e"},
            {"label": "Online and Distance Education", "value": "5a8c80f7c698300375c76d82"},
            {"label": "Outdoor Education", "value": "5a8c80f6c698300375c76d51"},
            {"label": "Science and Mathematics Education", "value": "5a8c80f7c698300375c76d69"},
            {"label": "Secondary Education", "value": "5a8c80f6c698300375c76d50"},
            {
                "label": "Social and Philosophical Foundations of Education",
                "value": "5a8c80f7c698300375c76d64",
            },
            {"label": "Special Education and Teaching", "value": "5a8c80f6c698300375c76d5a"},
            {
                "label": "Student Counseling and Personnel Services",
                "value": "5a8c80f7c698300375c76d62",
            },
            {
                "label": "Teacher Education and Professional Development",
                "value": "5a8c80f7c698300375c76d7a",
                "children": [
                    {
                        "label": "Teacher Education and Professional Development (general)",
                        "value": "5a8c80f7c698300375c76d7a",
                    },
                    {
                        "label": "Adult and Continuing Education and Teaching",
                        "value": "5a8c80f7c698300375c76d7c",
                    },
                    {
                        "label": "Elementary Education and Teaching",
                        "value": "5a8c80f7c698300375c76d7d",
                    },
                    {"label": "Higher Education and Teaching", "value": "5a8c80f7c698300375c76d7f"},
                    {
                        "label": "Junior High, Intermediate, Middle School Education and Teaching",
                        "value": "5a8c80f7c698300375c76d80",
                    },
                    {
                        "label": "Pre-Elementary, Early Childhood, Kindergarten Teacher Education",
                        "value": "5a8c80f7c698300375c76d7e",
                    },
                    {
                        "label": "Secondary Education and Teaching",
                        "value": "5a8c80f7c698300375c76d7b",
                    },
                    {
                        "label": "Other Teacher Education and Professional Development",
                        "value": "5a8c80f7c698300375c76d81",
                    },
                ],
            },
            {"label": "Vocational Education", "value": "5a8c80f6c698300375c76d4f"},
            {"label": "Other Education", "value": "5a8c80f7c698300375c76d65"},
        ],
    },
    {
        "label": "Law",
        "value": "5a8c80f0c698300375c76c07",
        "children": [
            {"label": "Law (general)", "value": "5a8c80f0c698300375c76c07"},
            {"label": "Accounting Law", "value": "5a8c80f2c698300375c76c63"},
            {"label": "Administrative Law", "value": "5a8c80f0c698300375c76c18"},
            {"label": "Admiralty", "value": "5a8c80f1c698300375c76c40"},
            {"label": "Agency", "value": "5a8c80f1c698300375c76c45"},
            {"label": "Agriculture Law", "value": "5a8c80f2c698300375c76c64"},
            {"label": "Air and Space Law", "value": "5a8c80f1c698300375c76c43"},
            {"label": "Animal Law", "value": "5a8c80f2c698300375c76c7a"},
            {"label": "Antitrust and Trade Regulation", "value": "5a8c80f1c698300375c76c2b"},
            {"label": "Banking and Finance Law", "value": "5a8c80f1c698300375c76c28"},
            {"label": "Bankruptcy Law", "value": "5a8c80f2c698300375c76c6d"},
            {"label": "Business Organizations Law", "value": "5a8c80f0c698300375c76c12"},
            {"label": "Civil Law", "value": "5a8c80f1c698300375c76c3a"},
            {"label": "Civil Procedure", "value": "5a8c80f2c698300375c76c72"},
            {"label": "Civil Rights and Discrimination", "value": "5a8c80f1c698300375c76c3b"},
            {"label": "Commercial Law", "value": "5a8c80f1c698300375c76c42"},
            {"label": "Common Law", "value": "5a8c80f2c698300375c76c7b"},
            {"label": "Communications Law", "value": "5a8c80f2c698300375c76c78"},
            {"label": "Comparative and Foreign Law", "value": "5a8c80f2c698300375c76c6c"},
            {"label": "Computer Law", "value": "5a8c80f1c698300375c76c22"},
            {"label": "Conflict of Laws", "value": "5a8c80f0c698300375c76c0c"},
            {"label": "Constitutional Law", "value": "5a8c80f1c698300375c76c3e"},
            {"label": "Construction Law", "value": "5a8c80f2c698300375c76c56"},
            {"label": "Consumer Protection Law", "value": "5a8c80f2c698300375c76c79"},
            {"label": "Contracts", "value": "5a8c80f2c698300375c76c5c"},
            {"label": "Courts", "value": "5a8c80f1c698300375c76c36"},
            {"label": "Criminal Law", "value": "5a8c80f2c698300375c76c52"},
            {"label": "Criminal Procedure", "value": "5a8c80f0c698300375c76c0d"},
            {"label": "Cultural Heritage Law", "value": "5a8c80f0c698300375c76c08"},
            {"label": "Disability Law", "value": "5a8c80f2c698300375c76c5d"},
            {"label": "Disaster Law", "value": "5a8c80f1c698300375c76c39"},
            {"label": "Dispute Resolution and Arbitration", "value": "5a8c80f1c698300375c76c3d"},
            {"label": "Education Law", "value": "5a8c80f1c698300375c76c25"},
            {"label": "Elder Law", "value": "5a8c80f1c698300375c76c27"},
            {"label": "Election Law", "value": "5a8c80f1c698300375c76c24"},
            {"label": "Energy and Utilities Law", "value": "5a8c80f2c698300375c76c55"},
            {"label": "Entertainment, Arts, and Sports Law", "value": "5a8c80f2c698300375c76c54"},
            {"label": "Environmental Law", "value": "5a8c80f2c698300375c76c75"},
            {"label": "Estates and Trusts", "value": "5a8c80f1c698300375c76c44"},
            {"label": "European Law", "value": "5a8c80f2c698300375c76c70"},
            {"label": "Evidence", "value": "5a8c80f0c698300375c76c17"},
            {"label": "Family Law", "value": "5a8c80f2c698300375c76c5f"},
            {"label": "First Amendment", "value": "5a8c80f2c698300375c76c6a"},
            {"label": "Food and Drug Law", "value": "5a8c80f0c698300375c76c1c"},
            {"label": "Fourteenth Amendment", "value": "5a8c80f1c698300375c76c46"},
            {"label": "Fourth Amendment", "value": "5a8c80f2c698300375c76c51"},
            {"label": "Gaming Law", "value": "5a8c80f1c698300375c76c2e"},
            {"label": "Government Contracts", "value": "5a8c80f1c698300375c76c30"},
            {"label": "Health Law and Policy", "value": "5a8c80f2c698300375c76c71"},
            {"label": "Housing Law", "value": "5a8c80f2c698300375c76c5a"},
            {"label": "Human Rights Law", "value": "5a8c80f1c698300375c76c34"},
            {"label": "Immigration Law", "value": "5a8c80f0c698300375c76c1b"},
            {"label": "Indian and Aboriginal Law", "value": "5a8c80f1c698300375c76c23"},
            {"label": "Insurance Law", "value": "5a8c80f1c698300375c76c37"},
            {"label": "Intellectual Property Law", "value": "5a8c80f2c698300375c76c4e"},
            {"label": "International Humanitarian Law", "value": "5a8c80f0c698300375c76c1d"},
            {"label": "International Law", "value": "5a8c80f2c698300375c76c53"},
            {"label": "International Trade Law", "value": "5a8c80f1c698300375c76c29"},
            {"label": "Internet Law", "value": "5a8c80f2c698300375c76c69"},
            {"label": "Judges", "value": "5a8c80f0c698300375c76c10"},
            {"label": "Jurisdiction", "value": "5a8c80f1c698300375c76c26"},
            {"label": "Jurisprudence", "value": "5a8c80f2c698300375c76c62"},
            {"label": "Juvenile Law", "value": "5a8c80f0c698300375c76c1f"},
            {"label": "Labor and Employment Law", "value": "5a8c80f1c698300375c76c33"},
            {"label": "Land Use Law", "value": "5a8c80f1c698300375c76c21"},
            {"label": "Law and Economics", "value": "5a8c80f2c698300375c76c4f"},
            {"label": "Law and Gender", "value": "5a8c80f0c698300375c76c16"},
            {"label": "Law and Philosophy", "value": "5a8c80f2c698300375c76c58"},
            {"label": "Law and Politics", "value": "5a8c80f1c698300375c76c2a"},
            {"label": "Law and Psychology", "value": "5a8c80f2c698300375c76c60"},
            {"label": "Law and Race", "value": "5a8c80f2c698300375c76c5e"},
            {"label": "Law and Society", "value": "5a8c80f1c698300375c76c4b"},
            {"label": "Law Enforcement and Corrections", "value": "5a8c80f1c698300375c76c2f"},
            {"label": "Law of the Sea", "value": "5a8c80f1c698300375c76c4a"},
            {"label": "Legal Biography", "value": "5a8c80f1c698300375c76c38"},
            {"label": "Legal Education", "value": "5a8c80f1c698300375c76c2c"},
            {
                "label": "Legal Ethics and Professional Responsibility",
                "value": "5a8c80f1c698300375c76c48",
            },
            {"label": "Legal History", "value": "5a8c80f1c698300375c76c49"},
            {"label": "Legal Profession", "value": "5a8c80f2c698300375c76c76"},
            {"label": "Legal Remedies", "value": "5a8c80f2c698300375c76c73"},
            {"label": "Legal Writing and Research", "value": "5a8c80f0c698300375c76c0b"},
            {"label": "Legislation", "value": "5a8c80f2c698300375c76c67"},
            {"label": "Litigation", "value": "5a8c80f1c698300375c76c3f"},
            {"label": "Marketing Law", "value": "5a8c80f2c698300375c76c50"},
            {"label": "Medical Jurisprudence", "value": "5a8c80f1c698300375c76c2d"},
            {"label": "Military, War, and Peace", "value": "5a8c80f0c698300375c76c14"},
            {"label": "National Security Law", "value": "5a8c80f2c698300375c76c74"},
            {"label": "Natural Law", "value": "5a8c80f2c698300375c76c77"},
            {"label": "Natural Resources Law", "value": "5a8c80f0c698300375c76c09"},
            {"label": "Nonprofit Organizations Law", "value": "5a8c80f1c698300375c76c4c"},
            {"label": "Oil, Gas, and Mineral Law", "value": "5a8c80f1c698300375c76c3c"},
            {"label": "Organizations Law", "value": "5a8c80f2c698300375c76c59"},
            {"label": "President/Executive Department", "value": "5a8c80f1c698300375c76c47"},
            {"label": "Privacy Law", "value": "5a8c80f0c698300375c76c0e"},
            {"label": "Property Law and Real Estate", "value": "5a8c80f2c698300375c76c7c"},
            {"label": "Public Law and Legal Theory", "value": "5a8c80f0c698300375c76c0f"},
            {"label": "Religion Law", "value": "5a8c80f0c698300375c76c11"},
            {"label": "Retirement Security Law", "value": "5a8c80f2c698300375c76c68"},
            {"label": "Rule of Law", "value": "5a8c80f1c698300375c76c31"},
            {"label": "Science and Technology Law", "value": "5a8c80f0c698300375c76c15"},
            {"label": "Second Amendment", "value": "5a8c80f1c698300375c76c32"},
            {"label": "Secured Transactions", "value": "5a8c80f2c698300375c76c6f"},
            {"label": "Securities Law", "value": "5a8c80f2c698300375c76c6b"},
            {"label": "Sexuality and the Law", "value": "5a8c80f1c698300375c76c35"},
            {"label": "Social Welfare Law", "value": "5a8c80f1c698300375c76c4d"},
            {"label": "State and Local Government Law", "value": "5a8c80f0c698300375c76c0a"},
            {"label": "Supreme Court of the United States", "value": "5a8c80f2c698300375c76c6e"},
            {"label": "Taxation-Federal", "value": "5a8c80f0c698300375c76c19"},
            {"label": "Taxation-Federal Estate and Gift", "value": "5a8c80f0c698300375c76c20"},
            {"label": "Taxation-State and Local", "value": "5a8c80f2c698300375c76c65"},
            {"label": "Taxation-Transnational", "value": "5a8c80f0c698300375c76c1e"},
            {"label": "Tax Law", "value": "5a8c80f0c698300375c76c13"},
            {"label": "Torts", "value": "5a8c80f2c698300375c76c61"},
            {"label": "Transnational Law", "value": "5a8c80f2c698300375c76c66"},
            {"label": "Transportation Law", "value": "5a8c80f2c698300375c76c5b"},
            {"label": "Water Law", "value": "5a8c80f0c698300375c76c1a"},
            {"label": "Workers' Compensation Law", "value": "5a8c80f1c698300375c76c41"},
            {"label": "Other Law", "value": "5a8c80f2c698300375c76c57"},
        ],
    },
    {
        "label": "Social and Behavioral Sciences",
        "value": "5a8c80f7c698300375c76d84",
        "children": [
            {
                "label": "Social and Behavioral Sciences (general)",
                "value": "5a8c80f7c698300375c76d84",
            },
            {
                "label": "Agricultural and Resource Economics",
                "value": "5a8c80f8c698300375c76db6",
                "children": [
                    {
                        "label": "Agricultural and Resource Economics (general)",
                        "value": "5a8c80f8c698300375c76db6",
                    },
                    {"label": "Food Security", "value": "5a8c80f8c698300375c76db7"},
                ],
            },
            {"label": "Animal Studies", "value": "5a8c80f9c698300375c76df3"},
            {
                "label": "Anthropology",
                "value": "5a8c80f9c698300375c76df6",
                "children": [
                    {"label": "Anthropology (general)", "value": "5a8c80f9c698300375c76df6"},
                    {"label": "Archaeological Anthropology", "value": "5a8c80f9c698300375c76dfb"},
                    {
                        "label": "Biological and Physical Anthropology",
                        "value": "5a8c80f9c698300375c76dfc",
                    },
                    {"label": "Folklore", "value": "5a8c80f9c698300375c76df8"},
                    {"label": "Linguistic Anthropology", "value": "5a8c80f9c698300375c76df9"},
                    {
                        "label": "Social and Cultural Anthropology",
                        "value": "5a8c80f9c698300375c76dfa",
                    },
                    {"label": "Other Anthropology", "value": "5a8c80f9c698300375c76df7"},
                ],
            },
            {
                "label": "Communication",
                "value": "5a8c80f9c698300375c76e0d",
                "children": [
                    {"label": "Communication (general)", "value": "5a8c80f9c698300375c76e0d"},
                    {"label": "Broadcast and Video Studies", "value": "5a8c80f9c698300375c76e14"},
                    {
                        "label": "Communication Technology and New Media",
                        "value": "5a8c80f9c698300375c76e0f",
                    },
                    {"label": "Critical and Cultural Studies", "value": "5a8c80f9c698300375c76e13"},
                    {
                        "label": "Gender, Race, Sexuality, and Ethnicity in Communication",
                        "value": "5a8c80f9c698300375c76e19",
                    },
                    {"label": "Graphic Communications", "value": "5a8c80f9c698300375c76e1a"},
                    {"label": "Health Communication", "value": "5a8c80f9c698300375c76e16"},
                    {
                        "label": "International and Intercultural Communication",
                        "value": "5a8c80f9c698300375c76e17",
                    },
                    {
                        "label": "Interpersonal and Small Group Communication",
                        "value": "5a8c80f9c698300375c76e12",
                    },
                    {"label": "Journalism Studies", "value": "5a8c80f9c698300375c76e11"},
                    {"label": "Mass Communication", "value": "5a8c80f9c698300375c76e1e"},
                    {"label": "Organizational Communication", "value": "5a8c80f9c698300375c76e15"},
                    {
                        "label": "Public Relations and Advertising",
                        "value": "5a8c80f9c698300375c76e10",
                    },
                    {"label": "Publishing", "value": "5a8c80f9c698300375c76e0e"},
                    {
                        "label": "Social Influence and Political Communication",
                        "value": "5a8c80f9c698300375c76e1d",
                    },
                    {"label": "Social Media", "value": "5a8c80f9c698300375c76e18"},
                    {"label": "Speech and Rhetorical Studies", "value": "5a8c80f9c698300375c76e1b"},
                    {"label": "Other Communication", "value": "5a8c80f9c698300375c76e1c"},
                ],
            },
            {
                "label": "Counseling",
                "value": "5a8c80f8c698300375c76dd2",
                "children": [
                    {"label": "Counseling (general)", "value": "5a8c80f8c698300375c76dd2"},
                    {"label": "Counselor Education", "value": "5a8c80f8c698300375c76dd3"},
                ],
            },
            {
                "label": "Economics",
                "value": "5a8c80f8c698300375c76dbe",
                "children": [
                    {"label": "Economics (general)", "value": "5a8c80f8c698300375c76dbe"},
                    {"label": "Behavioral Economics", "value": "5a8c80f8c698300375c76dc5"},
                    {"label": "Econometrics", "value": "5a8c80f8c698300375c76dc7"},
                    {"label": "Economic History", "value": "5a8c80f8c698300375c76dc4"},
                    {"label": "Economic Theory", "value": "5a8c80f8c698300375c76dca"},
                    {"label": "Finance", "value": "5a8c80f8c698300375c76dbf"},
                    {"label": "Growth and Development", "value": "5a8c80f8c698300375c76dc8"},
                    {"label": "Health Economics", "value": "5a8c80f8c698300375c76dcd"},
                    {"label": "Income Distribution", "value": "5a8c80f8c698300375c76dc2"},
                    {"label": "Industrial Organization", "value": "5a8c80f8c698300375c76dc9"},
                    {"label": "International Economics", "value": "5a8c80f8c698300375c76dcc"},
                    {"label": "Labor Economics", "value": "5a8c80f8c698300375c76dc3"},
                    {"label": "Macroeconomics", "value": "5a8c80f8c698300375c76dcb"},
                    {"label": "Political Economy", "value": "5a8c80f8c698300375c76dc0"},
                    {"label": "Public Economics", "value": "5a8c80f8c698300375c76dce"},
                    {"label": "Regional Economics", "value": "5a8c80f8c698300375c76dc6"},
                    {"label": "Other Economics", "value": "5a8c80f8c698300375c76dc1"},
                ],
            },
            {"label": "Environmental Studies", "value": "5a8c80f8c698300375c76dbd"},
            {"label": "Food Studies", "value": "5a8c80f7c698300375c76d85"},
            {
                "label": "Geography",
                "value": "5a8c80f7c698300375c76d86",
                "children": [
                    {"label": "Geography (general)", "value": "5a8c80f7c698300375c76d86"},
                    {
                        "label": "Geographic Information Sciences",
                        "value": "5a8c80f7c698300375c76d88",
                    },
                    {"label": "Human Geography", "value": "5a8c80f7c698300375c76d89"},
                    {"label": "Nature and Society Relations", "value": "5a8c80f7c698300375c76d8c"},
                    {
                        "label": "Physical and Environmental Geography",
                        "value": "5a8c80f7c698300375c76d8a",
                    },
                    {"label": "Remote Sensing", "value": "5a8c80f7c698300375c76d8b"},
                    {"label": "Spatial Science", "value": "5a8c80f7c698300375c76d8d"},
                    {"label": "Other Geography", "value": "5a8c80f7c698300375c76d87"},
                ],
            },
            {
                "label": "International and Area Studies",
                "value": "5a8c80f7c698300375c76d8e",
                "children": [
                    {
                        "label": "International and Area Studies (general)",
                        "value": "5a8c80f7c698300375c76d8e",
                    },
                    {"label": "African Studies", "value": "5a8c80f7c698300375c76d92"},
                    {"label": "Asian Studies", "value": "5a8c80f7c698300375c76d90"},
                    {"label": "Eastern European Studies", "value": "5a8c80f7c698300375c76d91"},
                    {"label": "Latin American Studies", "value": "5a8c80f7c698300375c76d8f"},
                    {
                        "label": "Near and Middle Eastern Studies",
                        "value": "5a8c80f7c698300375c76d94",
                    },
                    {
                        "label": "Soviet and Post-Soviet Studies",
                        "value": "5a8c80f7c698300375c76d93",
                    },
                    {
                        "label": "Other International and Area Studies",
                        "value": "5a8c80f7c698300375c76d95",
                    },
                ],
            },
            {"label": "Leadership Studies", "value": "5a8c80f8c698300375c76dd1"},
            {
                "label": "Legal Studies",
                "value": "5a8c80f8c698300375c76db8",
                "children": [
                    {"label": "Legal Studies (general)", "value": "5a8c80f8c698300375c76db8"},
                    {
                        "label": "Criminology and Criminal Justice",
                        "value": "5a8c80f8c698300375c76dbb",
                    },
                    {
                        "label": "Forensic Science and Technology",
                        "value": "5a8c80f8c698300375c76dbc",
                    },
                    {"label": "Legal Theory", "value": "5a8c80f8c698300375c76dba"},
                    {"label": "Other Legal Studies", "value": "5a8c80f8c698300375c76db9"},
                ],
            },
            {"label": "Leisure Studies", "value": "5a8c80f8c698300375c76dd0"},
            {
                "label": "Library and Information Science",
                "value": "5a8c80f8c698300375c76dd4",
                "children": [
                    {
                        "label": "Library and Information Science (general)",
                        "value": "5a8c80f8c698300375c76dd4",
                    },
                    {"label": "Archival Science", "value": "5a8c80f8c698300375c76dd6"},
                    {"label": "Cataloging and Metadata", "value": "5a8c80f8c698300375c76dd7"},
                    {
                        "label": "Collection Development and Management",
                        "value": "5a8c80f8c698300375c76dda",
                    },
                    {"label": "Information Literacy", "value": "5a8c80f8c698300375c76dd8"},
                    {"label": "Scholarly Communication", "value": "5a8c80f8c698300375c76dd9"},
                    {"label": "Scholarly Publishing", "value": "5a8c80f8c698300375c76dd5"},
                ],
            },
            {
                "label": "Linguistics",
                "value": "5a8c80f9c698300375c76dfd",
                "children": [
                    {"label": "Linguistics (general)", "value": "5a8c80f9c698300375c76dfd"},
                    {
                        "label": "Anthropological Linguistics and Sociolinguistics",
                        "value": "5a8c80f9c698300375c76e02",
                    },
                    {"label": "Applied Linguistics", "value": "5a8c80f9c698300375c76dfe"},
                    {
                        "label": "Comparative and Historical Linguistics",
                        "value": "5a8c80f9c698300375c76e09",
                    },
                    {"label": "Computational Linguistics", "value": "5a8c80f9c698300375c76dff"},
                    {
                        "label": "Discourse and Text Linguistics",
                        "value": "5a8c80f9c698300375c76e0a",
                    },
                    {
                        "label": "First and Second Language Acquisition",
                        "value": "5a8c80f9c698300375c76e0b",
                    },
                    {
                        "label": "Language Description and Documentation",
                        "value": "5a8c80f9c698300375c76e07",
                    },
                    {"label": "Morphology", "value": "5a8c80f9c698300375c76e04"},
                    {"label": "Phonetics and Phonology", "value": "5a8c80f9c698300375c76e03"},
                    {
                        "label": "Psycholinguistics and Neurolinguistics",
                        "value": "5a8c80f9c698300375c76e00",
                    },
                    {"label": "Semantics and Pragmatics", "value": "5a8c80f9c698300375c76e05"},
                    {"label": "Syntax", "value": "5a8c80f9c698300375c76e08"},
                    {
                        "label": "Typological Linguistics and Linguistic Diversity",
                        "value": "5a8c80f9c698300375c76e01",
                    },
                    {"label": "Other Linguistics", "value": "5a8c80f9c698300375c76e06"},
                ],
            },
            {"label": "Organization Development", "value": "5a8c80f9c698300375c76e1f"},
            {
                "label": "Political Science",
                "value": "5a8c80f8c698300375c76daf",
                "children": [
                    {"label": "Political Science (general)", "value": "5a8c80f8c698300375c76daf"},
                    {"label": "American Politics", "value": "5a8c80f8c698300375c76db5"},
                    {"label": "Comparative Politics", "value": "5a8c80f8c698300375c76db2"},
                    {"label": "International Relations", "value": "5a8c80f8c698300375c76db0"},
                    {"label": "Models and Methods", "value": "5a8c80f8c698300375c76db1"},
                    {"label": "Political Theory", "value": "5a8c80f8c698300375c76db4"},
                    {"label": "Other Political Science", "value": "5a8c80f8c698300375c76db3"},
                ],
            },
            {
                "label": "Psychology",
                "value": "5a8c80f7c698300375c76d98",
                "children": [
                    {"label": "Psychology (general)", "value": "5a8c80f7c698300375c76d98"},
                    {"label": "Applied Behavior Analysis", "value": "5a8c80f8c698300375c76dad"},
                    {"label": "Biological Psychology", "value": "5a8c80f7c698300375c76da0"},
                    {"label": "Child Psychology", "value": "5a8c80f7c698300375c76d9e"},
                    {"label": "Clinical Psychology", "value": "5a8c80f8c698300375c76dab"},
                    {"label": "Cognition and Perception", "value": "5a8c80f7c698300375c76d9b"},
                    {"label": "Cognitive Psychology", "value": "5a8c80f7c698300375c76d9d"},
                    {"label": "Community Psychology", "value": "5a8c80f7c698300375c76d9c"},
                    {"label": "Comparative Psychology", "value": "5a8c80f7c698300375c76d9a"},
                    {"label": "Counseling Psychology", "value": "5a8c80f8c698300375c76da7"},
                    {"label": "Developmental Psychology", "value": "5a8c80f8c698300375c76da3"},
                    {
                        "label": "Experimental Analysis of Behavior",
                        "value": "5a8c80f7c698300375c76da1",
                    },
                    {"label": "Health Psychology", "value": "5a8c80f8c698300375c76da4"},
                    {
                        "label": "Industrial and Organizational Psychology",
                        "value": "5a8c80f8c698300375c76da6",
                    },
                    {"label": "Multicultural Psychology", "value": "5a8c80f8c698300375c76dae"},
                    {"label": "Pain Management", "value": "5a8c80f8c698300375c76da9"},
                    {
                        "label": "Personality and Social Contexts",
                        "value": "5a8c80f8c698300375c76da5",
                    },
                    {"label": "Quantitative Psychology", "value": "5a8c80f7c698300375c76d9f"},
                    {"label": "School Psychology", "value": "5a8c80f8c698300375c76da8"},
                    {"label": "Social Psychology", "value": "5a8c80f7c698300375c76da2"},
                    {"label": "Theory and Philosophy", "value": "5a8c80f8c698300375c76daa"},
                    {"label": "Transpersonal Psychology", "value": "5a8c80f7c698300375c76d99"},
                    {"label": "Other Psychology", "value": "5a8c80f8c698300375c76dac"},
                ],
            },
            {
                "label": "Public Affairs, Public Policy and Public Administration",
                "value": "5a8c80f8c698300375c76ddb",
                "children": [
                    {
                        "label": "Public Affairs, Public Policy and Public Administration (general)",
                        "value": "5a8c80f8c698300375c76ddb",
                    },
                    {"label": "Defense and Security Studies", "value": "5a8c80f9c698300375c76df2"},
                    {"label": "Economic Policy", "value": "5a8c80f8c698300375c76ddf"},
                    {"label": "Education Policy", "value": "5a8c80f9c698300375c76de9"},
                    {
                        "label": "Emergency and Disaster Management",
                        "value": "5a8c80f9c698300375c76dee",
                    },
                    {"label": "Energy Policy", "value": "5a8c80f9c698300375c76de6"},
                    {"label": "Environmental Policy", "value": "5a8c80f9c698300375c76df0"},
                    {"label": "Health Policy", "value": "5a8c80f9c698300375c76de2"},
                    {"label": "Infrastructure", "value": "5a8c80f9c698300375c76de7"},
                    {"label": "Military and Veterans Studies", "value": "5a8c80f8c698300375c76ddc"},
                    {"label": "Peace and Conflict", "value": "5a8c80f9c698300375c76de1"},
                    {
                        "label": "Policy Design, Analysis, and Evaluation",
                        "value": "5a8c80f9c698300375c76dea",
                    },
                    {
                        "label": "Policy History, Theory, and Methods",
                        "value": "5a8c80f8c698300375c76dde",
                    },
                    {"label": "Public Administration", "value": "5a8c80f9c698300375c76df1"},
                    {"label": "Public Affairs", "value": "5a8c80f9c698300375c76de8"},
                    {"label": "Public Policy", "value": "5a8c80f9c698300375c76deb"},
                    {
                        "label": "Recreation, Parks and Tourism Administration",
                        "value": "5a8c80f9c698300375c76de3",
                    },
                    {"label": "Science and Technology Policy", "value": "5a8c80f9c698300375c76ded"},
                    {"label": "Social Policy", "value": "5a8c80f9c698300375c76de0"},
                    {"label": "Social Welfare", "value": "5a8c80f9c698300375c76de4"},
                    {"label": "Terrorism Studies", "value": "5a8c80f8c698300375c76ddd"},
                    {"label": "Transportation", "value": "5a8c80f9c698300375c76dec"},
                    {"label": "Urban Studies", "value": "5a8c80f9c698300375c76de5"},
                    {
                        "label": "Other Public Affairs, Public Policy and Public Administration",
                        "value": "5a8c80f9c698300375c76def",
                    },
                ],
            },
            {"label": "Science and Technology Studies", "value": "5a8c80f9c698300375c76df4"},
            {"label": "Social Statistics", "value": "5a8c80f9c698300375c76e0c"},
            {"label": "Social Work", "value": "5a8c80f8c698300375c76dcf"},
            {
                "label": "Sociology",
                "value": "5a8c80fac698300375c76e20",
                "children": [
                    {"label": "Sociology (general)", "value": "5a8c80fac698300375c76e20"},
                    {"label": "Aging and the Life Course", "value": "5a8c80fac698300375c76e46"},
                    {"label": "Alcohol, Drugs, Tobacco", "value": "5a8c80fac698300375c76e3a"},
                    {
                        "label": "Altruism, Morality, and Social Solidarity",
                        "value": "5a8c80fac698300375c76e53",
                    },
                    {"label": "Animals and Society", "value": "5a8c80fac698300375c76e45"},
                    {"label": "Asia and Asian America", "value": "5a8c80fac698300375c76e32"},
                    {"label": "Body and Embodiment", "value": "5a8c80fac698300375c76e52"},
                    {"label": "Children and Youth", "value": "5a8c80fac698300375c76e47"},
                    {
                        "label": "Collective Behavior and Social Movements",
                        "value": "5a8c80fac698300375c76e39",
                    },
                    {
                        "label": "Communication, Information Technologies, and Media Sociology",
                        "value": "5a8c80fac698300375c76e34",
                    },
                    {"label": "Community and Urban Sociology", "value": "5a8c80fac698300375c76e25"},
                    {
                        "label": "Comparative and Historical Sociology",
                        "value": "5a8c80fac698300375c76e43",
                    },
                    {"label": "Consumers and Consumption", "value": "5a8c80fac698300375c76e36"},
                    {"label": "Crime, Law, and Deviance", "value": "5a8c80fac698300375c76e2b"},
                    {"label": "Culture", "value": "5a8c80fac698300375c76e51"},
                    {"label": "Development", "value": "5a8c80fac698300375c76e33"},
                    {"label": "Disability and Society", "value": "5a8c80fac698300375c76e41"},
                    {"label": "Economic Sociology", "value": "5a8c80fac698300375c76e2d"},
                    {"label": "Environmental Sociology", "value": "5a8c80fac698300375c76e2f"},
                    {
                        "label": "Ethnomethodology and Conservation Analysis",
                        "value": "5a8c80fac698300375c76e27",
                    },
                    {
                        "label": "Evolution, Biology, and Society",
                        "value": "5a8c80fac698300375c76e21",
                    },
                    {"label": "Family", "value": "5a8c80fac698300375c76e4c"},
                    {
                        "label": "Global and Transnational Sociology",
                        "value": "5a8c80fac698300375c76e30",
                    },
                    {"label": "History of Sociology", "value": "5a8c80fac698300375c76e4f"},
                    {"label": "Human Rights", "value": "5a8c80fac698300375c76e23"},
                    {
                        "label": "Inequality, Poverty, and Mobility",
                        "value": "5a8c80fac698300375c76e35",
                    },
                    {"label": "International Migration", "value": "5a8c80fac698300375c76e22"},
                    {"label": "Labor and Labor Movements", "value": "5a8c80fac698300375c76e48"},
                    {"label": "Latina/o Sociology", "value": "5a8c80fac698300375c76e3d"},
                    {"label": "Marxist Sociology", "value": "5a8c80fac698300375c76e4a"},
                    {"label": "Mathematical Sociology", "value": "5a8c80fac698300375c76e4d"},
                    {"label": "Medical Sociology", "value": "5a8c80fac698300375c76e4e"},
                    {"label": "Mental Health", "value": "5a8c80fac698300375c76e2e"},
                    {"label": "Methodology", "value": "5a8c80fac698300375c76e2c"},
                    {
                        "label": "Organizations, Occupations, and Work",
                        "value": "5a8c80fac698300375c76e38",
                    },
                    {
                        "label": "Peace, War, and Social Conflict",
                        "value": "5a8c80fac698300375c76e42",
                    },
                    {
                        "label": "Political Economy of the World System",
                        "value": "5a8c80fac698300375c76e3b",
                    },
                    {"label": "Political Sociology", "value": "5a8c80fac698300375c76e3f"},
                    {"label": "Population", "value": "5a8c80fac698300375c76e3e"},
                    {"label": "Race, Gender, and Class", "value": "5a8c80fac698300375c76e44"},
                    {"label": "Racial and Ethnic Minorities", "value": "5a8c80fac698300375c76e2a"},
                    {"label": "Rationality and Society", "value": "5a8c80fac698300375c76e28"},
                    {
                        "label": "Science, Knowledge, and Technology",
                        "value": "5a8c80fac698300375c76e40",
                    },
                    {"label": "Sex and Gender", "value": "5a8c80fac698300375c76e49"},
                    {"label": "Sexualities", "value": "5a8c80fac698300375c76e29"},
                    {
                        "label": "Social Psychology and Interaction",
                        "value": "5a8c80fac698300375c76e4b",
                    },
                    {
                        "label": "Sociological Practice and Public Sociology",
                        "value": "5a8c80fac698300375c76e24",
                    },
                    {"label": "Sociology of Education", "value": "5a8c80fac698300375c76e26"},
                    {"label": "Sociology of Law", "value": "5a8c80fac698300375c76e3c"},
                    {"label": "Sociology of Religion", "value": "5a8c80fac698300375c76e31"},
                    {"label": "Theory", "value": "5a8c80fac698300375c76e37"},
                    {"label": "Other Sociology", "value": "5a8c80fac698300375c76e50"},
                ],
            },
            {"label": "Sports Studies", "value": "5a8c80f9c698300375c76df5"},
            {"label": "Urban Studies and Planning", "value": "5a8c80f7c698300375c76d97"},
            {"label": "Other Social and Behavioral Sciences", "value": "5a8c80f7c698300375c76d96"},
        ],
    },
]


def _build_code_to_label() -> Dict[str, str]:
    """Map each subject id to the name label_for gives it.

    Names come from the rows you can tick, so a parent is named by its
    (general) row and reads "Sociology (general)" everywhere.
    """
    out: Dict[str, str] = {}

    def walk(nodes):
        for node in nodes:
            if node.get("children"):
                walk(node["children"])
            else:
                out[node["value"]] = node["label"]

    walk(SOCARXIV_CATEGORY_TREE)
    return out


SOCARXIV_CODE_TO_LABEL: Dict[str, str] = _build_code_to_label()


def _build_leaf_codes() -> set:
    """Return the set of leaf category codes, including the (general) leaves."""
    leaves: set = set()

    def walk(nodes):
        for node in nodes:
            if node.get("children"):
                walk(node["children"])
            else:
                leaves.add(node["value"])

    walk(SOCARXIV_CATEGORY_TREE)
    return leaves


SOCARXIV_LEAF_CODES: set = _build_leaf_codes()


def label_for(code: str) -> str:
    """Return the human-readable label for a SocArXiv category code."""
    return SOCARXIV_CODE_TO_LABEL.get(code, code)
