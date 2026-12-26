# Data Dictionary

This dictionary describes `data.csv` (semicolon-separated; 4,424 rows and 37 columns). The file header contains a trailing tab on "Daytime/evening attendance"; it is shown below without that tab for readability.

## Dataset-level notes

- **Rows:** 4,424 student records
- **Missing values:** none reported in the supplied file
- **Role:** 36 feature columns and 1 target column
- **Types:** integer categorical/binary/count fields, continuous numeric fields, and an object/string target
- **Code maps:** codes are nominal categories unless explicitly described as ordered or numeric

## Column definitions

| Column | Meaning | Dataset type | Role |
|---|---|---|---|
| Marital status | Student's marital-status category. | Integer / nominal | Feature |
| Application mode | Admission/application route. | Integer / nominal | Feature |
| Application order | The applicant's course-choice position. | Integer / ordered; 0–9 | Feature |
| Course | Undergraduate degree/program. | Integer / nominal | Feature |
| Daytime/evening attendance | Attendance schedule. | Integer / binary | Feature |
| Previous qualification | Qualification held before enrollment. | Integer / nominal | Feature |
| Previous qualification (grade) | Grade obtained for the previous qualification (0–200 scale in the documented data). | Float / continuous | Feature |
| Nacionality | Student nationality (the source spelling is retained). | Integer / nominal | Feature |
| Mother's qualification | Mother's highest/recorded qualification. | Integer / nominal | Feature |
| Father's qualification | Father's highest/recorded qualification. | Integer / nominal | Feature |
| Mother's occupation | Mother's occupation category. | Integer / nominal | Feature |
| Father's occupation | Father's occupation category. | Integer / nominal | Feature |
| Admission grade | Grade used for admission (0–200 scale in the documented data). | Float / continuous | Feature |
| Displaced | Whether the student is a displaced person relative to the institution. | Integer / binary | Feature |
| Educational special needs | Whether the student has educational special needs. | Integer / binary | Feature |
| Debtor | Whether the student is a debtor. | Integer / binary | Feature |
| Tuition fees up to date | Whether tuition fees are up to date. | Integer / binary | Feature |
| Gender | Student gender in the source encoding. | Integer / binary | Feature |
| Scholarship holder | Whether the student holds a scholarship. | Integer / binary | Feature |
| Age at enrollment | Student's age at enrollment, in years. | Integer / numeric | Feature |
| International | Whether the student is international. | Integer / binary | Feature |
| Curricular units 1st sem (credited) | Number of first-semester curricular units credited. | Integer / count | Feature |
| Curricular units 1st sem (enrolled) | Number of first-semester curricular units enrolled in. | Integer / count | Feature |
| Curricular units 1st sem (evaluations) | Number of first-semester curricular-unit evaluations. | Integer / count | Feature |
| Curricular units 1st sem (approved) | Number of first-semester curricular units approved. | Integer / count | Feature |
| Curricular units 1st sem (grade) | Average grade for first-semester curricular units (source scale). | Float / continuous | Feature |
| Curricular units 1st sem (without evaluations) | Number of first-semester curricular units without evaluations. | Integer / count | Feature |
| Curricular units 2nd sem (credited) | Number of second-semester curricular units credited. | Integer / count | Feature |
| Curricular units 2nd sem (enrolled) | Number of second-semester curricular units enrolled in. | Integer / count | Feature |
| Curricular units 2nd sem (evaluations) | Number of second-semester curricular-unit evaluations. | Integer / count | Feature |
| Curricular units 2nd sem (approved) | Number of second-semester curricular units approved. | Integer / count | Feature |
| Curricular units 2nd sem (grade) | Average grade for second-semester curricular units (source scale). | Float / continuous | Feature |
| Curricular units 2nd sem (without evaluations) | Number of second-semester curricular units without evaluations. | Integer / count | Feature |
| Unemployment rate | Macroeconomic unemployment-rate value for the context period (percent). | Float / continuous | Feature |
| Inflation rate | Macroeconomic inflation-rate value for the context period (percent). | Float / continuous | Feature |
| GDP | Macroeconomic GDP indicator/value for the context period. | Float / continuous | Feature |
| Target | Final outcome at the end of the expected course duration. | String / nominal; Dropout, Enrolled, Graduate | Target |

## General binary and small-code decodings

| Column | Code | Meaning |
|---|---:|---|
| Marital status | 1 | Single |
|  | 2 | Married |
|  | 3 | Widower |
|  | 4 | Divorced |
|  | 5 | Facto union |
|  | 6 | Legally separated |
| Daytime/evening attendance | 1 | Daytime |
|  | 0 | Evening |
| Displaced | 1 | Yes |
|  | 0 | No |
| Educational special needs | 1 | Yes |
|  | 0 | No |
| Debtor | 1 | Yes |
|  | 0 | No |
| Tuition fees up to date | 1 | Yes |
|  | 0 | No |
| Gender | 1 | Male |
|  | 0 | Female |
| Scholarship holder | 1 | Yes |
|  | 0 | No |
| International | 1 | Yes |
|  | 0 | No |

## Application mode

| Code | Meaning |
|---:|---|
| 1 | 1st phase - general contingent |
| 2 | Ordinance No. 612/93 |
| 5 | 1st phase - special contingent (Azores Island) |
| 7 | Holders of other higher courses |
| 10 | Ordinance No. 854-B/99 |
| 15 | International student (bachelor) |
| 16 | 1st phase - special contingent (Madeira Island) |
| 17 | 2nd phase - general contingent |
| 18 | 3rd phase - general contingent |
| 26 | Ordinance No. 533-A/99, item b2) (different plan) |
| 27 | Ordinance No. 533-A/99, item b3) (other institution) |
| 39 | Over 23 years old |
| 42 | Transfer |
| 43 | Change of course |
| 44 | Technological specialization diploma holders |
| 51 | Change of institution/course |
| 53 | Short cycle diploma holders |
| 57 | Change of institution/course (international) |

## Course

| Code | Course |
|---:|---|
| 33 | Biofuel Production Technologies |
| 171 | Animation and Multimedia Design |
| 8014 | Social Service (evening attendance) |
| 9003 | Agronomy |
| 9070 | Communication Design |
| 9085 | Veterinary Nursing |
| 9119 | Informatics Engineering |
| 9130 | Equinculture |
| 9147 | Management |
| 9238 | Social Service |
| 9254 | Tourism |
| 9500 | Nursing |
| 9556 | Oral Hygiene |
| 9670 | Advertising and Marketing Management |
| 9773 | Journalism and Communication |
| 9853 | Basic Education |
| 9991 | Management (evening attendance) |

## Previous qualification

| Code | Meaning |
|---:|---|
| 1 | Secondary education |
| 2 | Higher education - bachelor's degree |
| 3 | Higher education - degree |
| 4 | Higher education - master's |
| 5 | Higher education - doctorate |
| 6 | Frequency of higher education |
| 9 | 12th year of schooling - not completed |
| 10 | 11th year of schooling - not completed |
| 12 | Other - 11th year of schooling |
| 14 | 10th year of schooling |
| 15 | 10th year of schooling - not completed |
| 19 | Basic education 3rd cycle (9th/10th/11th year) or equivalent |
| 38 | Basic education 2nd cycle (6th/7th/8th year) or equivalent |
| 39 | Technological specialization course |
| 40 | Higher education - degree (1st cycle) |
| 42 | Professional higher technical course |
| 43 | Higher education - master (2nd cycle) |

## Nacionality

| Code | Nationality |
|---:|---|
| 1 | Portuguese |
| 2 | German |
| 6 | Spanish |
| 11 | Italian |
| 13 | Dutch |
| 14 | English |
| 17 | Lithuanian |
| 21 | Angolan |
| 22 | Cape Verdean |
| 24 | Guinean |
| 25 | Mozambican |
| 26 | Santomean |
| 32 | Turkish |
| 41 | Brazilian |
| 62 | Romanian |
| 100 | Moldovan (Republic of Moldova) |
| 101 | Mexican |
| 103 | Ukrainian |
| 105 | Russian |
| 108 | Cuban |
| 109 | Colombian |

## Mother's and father's qualification

The same common qualification labels apply to both columns. Father's qualification additionally includes codes 13, 20, 25, 31, and 33 shown below.

| Code | Meaning |
|---:|---|
| 1 | Secondary Education - 12th year of schooling or equivalent |
| 2 | Higher Education - bachelor's degree |
| 3 | Higher Education - degree |
| 4 | Higher Education - master's |
| 5 | Higher Education - doctorate |
| 6 | Frequency of higher education |
| 9 | 12th year of schooling - not completed |
| 10 | 11th year of schooling - not completed |
| 11 | 7th year (old) |
| 12 | Other - 11th year of schooling |
| 13 | 2nd year of complementary high school course |
| 14 | 10th year of schooling |
| 18 | General commerce course |
| 19 | Basic Education 3rd Cycle (9th/10th/11th year) or equivalent |
| 20 | Complementary high school course |
| 22 | Technical-professional course |
| 25 | Complementary high school course - not concluded |
| 26 | 7th year of schooling |
| 27 | 2nd cycle of the general high school course |
| 29 | 9th year of schooling - not completed |
| 30 | 8th year of schooling |
| 31 | General course of administration and commerce |
| 33 | Supplementary accounting and administration |
| 34 | Unknown |
| 35 | Cannot read or write |
| 36 | Can read without having a 4th year of schooling |
| 37 | Basic education 1st cycle (4th/5th year) or equivalent |
| 38 | Basic Education 2nd cycle (6th/7th/8th year) or equivalent |
| 39 | Technological specialization course |
| 40 | Higher Education - degree (1st cycle) |
| 41 | Specialized higher studies course |
| 42 | Professional higher technical course |
| 43 | Higher Education - master (2nd cycle) |
| 44 | Higher Education - doctorate (3rd cycle) |

## Mother's and father's occupation

The occupation fields use a Portuguese socioeconomic/ISCO-style code scheme. The labels below cover the codes present in this file.

| Code | Meaning |
|---:|---|
| 0 | Student |
| 1 | Representatives of legislative/executive bodies; directors and executive managers |
| 2 | Specialists in intellectual and scientific activities |
| 3 | Intermediate-level technicians and professions |
| 4 | Administrative staff |
| 5 | Personal services, security and safety workers, and sellers |
| 6 | Skilled agriculture, fisheries and forestry workers |
| 7 | Skilled industry, construction and craft workers |
| 8 | Plant/machine operators and assembly workers |
| 9 | Unskilled workers |
| 10 | Armed Forces professions |
| 90 | Other situation |
| 99 | Blank/unknown occupation |
| 101 | Armed Forces officers |
| 102 | Armed Forces sergeants |
| 103 | Other Armed Forces personnel |
| 112 | Directors of administrative and commercial services |
| 114 | Hotel, catering, trade and other services directors |
| 121 | Specialists in physical sciences, mathematics, engineering and related techniques |
| 122 | Health professionals |
| 123 | Teachers |
| 124 | Specialists in finance, accounting, administration and public/commercial relations |
| 125 | Specialists in information and communication technologies |
| 131 | Intermediate-level science and engineering technicians |
| 132 | Intermediate-level health technicians |
| 134 | Intermediate-level legal, social, sports, cultural and similar technicians |
| 135 | Information and communication technology technicians |
| 141 | Office workers, secretaries and data-processing operators |
| 143 | Data, accounting and administrative support operators |
| 144 | Other administrative support staff |
| 151 | Personal service workers |
| 152 | Sellers |
| 153 | Personal care workers |
| 154 | Protection and security services personnel |
| 161 | Market-oriented skilled agricultural and animal-production workers |
| 163 | Skilled forestry, fishery and hunting workers |
| 171 | Skilled construction workers, except electricians |
| 172 | Skilled metallurgical and metalworking workers |
| 173 | Skilled printing, precision-instrument, jewelry and related workers |
| 174 | Skilled workers in electricity and electronics |
| 175 | Workers in food processing, woodworking, clothing and other industries/crafts |
| 181 | Fixed-plant and machine operators |
| 182 | Assembly workers |
| 183 | Vehicle drivers and mobile-plant operators |
| 191 | Cleaning workers |
| 192 | Unskilled agriculture, animal-production, fisheries and forestry workers |
| 193 | Unskilled extractive-industry, construction, manufacturing and transport workers |
| 194 | Meal preparation assistants |
| 195 | Street vendors (except food) and street-service providers |

Not every occupation code is present in both parent columns. Codes should be interpreted as nominal categories; in particular, 99 denotes blank/unknown rather than an occupation.

## Source and interpretation

- Dataset source: UCI Machine Learning Repository, "Predict Students' Dropout and Academic Success" (DOI 10.24432/C5MC89).
- The supplied CSV preserves the source codes. Displayed code descriptions follow the dataset's published variable documentation.
- Some source label wording is translated/normalized here; for formal analysis, retain the numeric codes and verify terminology against the institution's original occupation/qualification classification.
