# Strong Box 
A landing platform to enable low cost Moon, Mars, and asteroid delivery via thrust vectored solid rocket motor semi-hard landings at approximately 100 miles/hr = 160 km/hr = 44.7 meter/sec.

<br><br>


## Product Requirement Document Table of Contents:
### 1	[Document Purpose](#sec-1-document-purpose)
### 1.1	[Requirement Identifiers](#sec-1-1-requirement-identifiers)
### 2	[Introduction](#sec-2-introduction)
### 2.1	[Hardware Block Diagram](#sec-2-1-hardware-block-diagram)
### 2.2	[Principle Functionality Explained](#sec-2-2-principle-functionality)
### 3	[Functional Requirements](#sec-3-functional-requirements)
### 3.1	[Electrical Requirements (ELEC-###)](#sec-3-1-electrical)
### 3.2	[Mechanical Requirements (MECH-###)](#sec-3-2-mechanical)
### 3.3	[Software Requirements (SOFT-###)](#sec-3-3-software)
### 3.4	[Interface Requirements (INTE-###)](#sec-3-4-interface)
### 4	[Non-Functional Requirements](#sec-4-non-functional)
### 4.1	[System Attributes Requirements (SYSA-###)](#sec-4-1-system-attributes)
### 4.2	[Project Management Requirements (PROJ-###)](#sec-4-2-project-management)
### 4.3	[Regulatory / Approbation Requirements (REGU-###)](#sec-4-3-regulatory)
### 4.4	[Certifications Requirements (CERT-###)](#sec-4-4-certifications)
### 5	[Reference & Support Documents](#sec-5-reference-documents)

<br><br>


## Revision History

Table 0 – Document version history <br>
|Version |Date       |Author(s)     |Notes                                                                              |
|--------|-----------|--------------|-----------------------------------------------------------------------------------|
|A	     |2026-12-27 |Blaze Sanders |Initial document with skeleton based on Table of Contents                          |
|B       |2027-01-01 |Arjun Srinivasan |Fixed duplicate IDs and MECH-003/004 typos, added MECH-008 and a mass budget   |

<br><br>  


## Abbreviations & Terminology

Table 1 – Local document acronyms and initialisms <br>
|Term	    |Definition                                                                                                   |
|---------|-------------------------------------------------------------------------------------------------------------|
|CONOPS   |Concept of Operations, a high-level description explaining why a system or operation is needed               |
|LLM      |Large Language Model, technology behind Artifical Intellience (AI) as of Dec 2026                            |
|NASA     |National Aeronautics and Space Administration, the USA government funded space agency                        |
|SpaceXSI |SpaceX Super Intelligence (aerospace * LLM), formely known as SpaceX Space Exploration Technology            |

<br><br>


<a id="sec-1-document-purpose" name="sec-1-document-purpose"></a>
### 1	Document Purpose 
This document defines both business and engineering requirements for the Strong Box platform.

<a id="sec-1-1-requirement-identifiers" name="sec-1-1-requirement-identifiers"></a>
#### 1.1	Requirement Identifier 
Each requirement has a unique identifier according to the following structure: Domain-\<Number>\[Tag]{Author} (e.g. SYSA-001[QC]{Blaze S} = System Attribute #1 regarding Quality Control authored by Blaze Sanders). Missing / out of order \<Number> metadata is ok, and is to be expected as [dumb requirements](https://www.youtube.com/watch?v=Njard7GDNXM) are added or subtracted.

Where Domain will be one of the following: CERT (certification), ELEC (electrical), MECH (mechanical), INTE (external interface), PROJ (project management), REGU (regulatory), SOFT (software), SYSA (system attribute). <br>

Where Tag may be one of the following short (< 10 characters preferred) tags to make database searching and filtering easier: Power, Interface, Strength, Bandwidth, Quantity, Cost, Location, Schedule, UX (User Experience), UI (User Interface), Color, Material, Sourcing, Safety, Security, API (Application Programing Interface), Testing, Logs, QC (Quality Control), QA (Quality Assurance), OS (Operating System), OTA (Over The Air updates), Process, Performance, ADD_NEW_TAGS_HERE. <br>

Where Author is a first name and first letter of the last name of the human that wrote the requirement. This will not be used to blame the author, but instead be used to ask the author what their thinking and base assumptions where when writing the requirement. [SOURCE](https://www.goodreads.com/quotes/11819361-1-question-every-requirement-each-should-come-with-the-name)

All units shall be metric International System of Units (SI), with imperial units added only for convenience for weight. If a numerical value is not labeled, assume SI units are being used. <br>

In expressing requirements, the following terminology will be used:
* shall means “is required to” and thus used to define exact must have requirements
* will means “it is true that” and thus used in statements of fact
* may means “is permitted to” and thus is used to allow flexibility to save time or money
* note is used for informational context and is not required to implement the specification 

<br><br>


<a id="sec-2-introduction" name="sec-2-introduction"></a>
### 2	Introduction
TODO

<br><br>


<a id="sec-2-1-hardware-block-diagram" name="sec-2-1-hardware-block-diagram"></a>
### 2.1	Hardware Block Diagram
TODO
'''mermaid
TODO
'''

<br><br>


<a id="sec-2-2-principle-functionality" name="sec-2-2-principle-functionality"></a>
### 2.2	Principle Functionality Explained
Using a fwew moving parts as possible with a Hollow Structural (Stainless) Steel (HSsS) frame filled with [Central American Air Plants](https://airplantshop.com/products/5-tillandsia-of-central-america/), [Antarctica McMurdo Dry Valley lichen](https://explorersweb.com/lichen-survives-space/#:~:text=Lichen%20from%20Antarctica%27s%20McMurdo%20Dry,conditions%2C”%20many%20still%20survived.), four [2.5 lbs carbon dioxide (CO2) bottles](https://www.thehomebrewstorefl.com/products/co2-gas-2-5lb), two [NVIDIA® Jetson AGX ORIN](https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-orin/), and twelve [5 MP (2560 x 1920) Sony IMX568 cameras](https://www.e-consystems.com/nvidia-cameras/jetson-agx-orin-cameras/5mp-imx568-global-shutter-mipi-camera.asp) inside [Ultem 1010](https://www.3dxtech.com/product/thermax-pei-using-ultem-1010) 3D printed enclosures with [M12x0.5 Lens Holders](https://www.edmundoptics.com/p/M12-mu-Video-Lens-Holder-for-Camera-Boards/20897?gad_source=1&gclid=CjwKCAjwnv-vBhBdEiwABCYQA6OeLSs9n51DloSTny7YeWQfSaP5r_7EBKPH8qJWXD1H1KISg5-zVhoClVcQAvD_BwE), and two [Class O](https://en.wikipedia.org/wiki/Model_rocket_motor_classification) solid rocket engines called [Aerotech O6000W-P](https://aerotech-rocketry.com/products/aerotech-o6000w-p-152mm-x-1120mm-single-use-dms-1-motor-kit-15600p) that extend out from frame acting as a crumble zone.

<br><br>


<a id="sec-3-functional-requirements" name="sec-3-functional-requirements"></a>
### 3	Functional Requirements
Functional requirements define observable and measurable behavior expected from Strong Box. Every functional requirement should be objectively testable and include a method of validation, acceptance criteria, and traceability to supporting test documentation when applicable. Whenever possible, requirements shall be written to support automated VERIFCATION and long-term regression testing.

<br><br>


<a id="sec-3-1-electrical" name="sec-3-1-electrical"></a>
### 3.1	Electrical Requirements (ELEC-###)
ELEC-001[Power]{Blaze S}: Strong Box shall consume less than 60.0 Watts (W) instanteously and consume less than 30.0 Watts on average.
> VERIFACTION: [PyVISA](https://www.pyvisa.com/) measurements over 24.0 hours running the concept of operations (CONOPS) defined in SYSA-002.

ELEC-002[Power]{Blaze S}: Strong Box shall produce at least 35.0 Watts instanteously and produce at least 30.0 Watts on average.
> VERIFACTION: [PyVISA](https://www.pyvisa.com/) measurements over 24.0 hours running the concept of operations (CONOPS) defined in SYSA-002.
> NOTE: Average solar panel is ~0.020 Watts per square centimeter

ELEC-003[Power]{Blaze S}: Strong Box shall store at least 60.0 Watt-hours of energy in super capicators.
> VERIFACTION: [PyVISA](https://www.pyvisa.com/) measurement over 2.00 hours.

ELEC-004[Power]{Blaze S}: The nominal Strong Box voltage shall be 13.0 VDC (±0.700 V).
> VERIFACTION: [PyVISA](https://www.pyvisa.com/) measurements over 24 hours running the concept of operations (CONOPS) defined in SYSA-002.

<br><br>


<a id="sec-3-2-mechanical" name="sec-3-2-mechanical"></a>
### 3.2	Mechanical Requirements (MECH-###)
MECH-001[Strength]{Blaze S}: The structural frame of Strong Box shall deflect less than 10 mm during impacts with solid surfaces at speed of 45 meters/sec (~100 miles/hr = 160 km/hr)
> VERIFACTION: SolidCraft analysis using TODO
> NOTE: This limit is for bending of the frame only. See MECH-008 for stopping distance.

MECH-006[Strength]{Blaze S}: The Strong Box operating range shall be TODO (Automative), and survive storage in a range of TODO
> VERIFACTION: SolidCraft analysis using TODO

MECH-002[Power]{Blaze S}: Strong Box shall use Class O solid rocket motors (largest allow for amateur rockectry).
> VERIFACTION: Test with [Tripoli Vegas Rocketry](https://www.tripolivegas.com/) 

MECH-003[Power]{Blaze S}: Strong Box shall be a cube smaller than 35 cm x 35 cm x 35 cm, with extrusions only for solid rocket motor casings.

MECH-004[Power]{Blaze S}: Strong Box total wet mass (with all consumable rocket propellant) shall be less than 75 kg, with a target dry mass of 27 kg.
> VERIFACTION: Earth scale showing less than 735.75 Newtons (N) which is approximately 165 lbs.

Table 2 – Starting mass budget, using two Aerotech O6000W motors at [31.5 kg loaded and 22.0 kg propellant each](https://www.thrustcurve.org/) <br>
|Item                                                        |Wet (kg) |Dry (kg) |
|------------------------------------------------------------|---------|---------|
|Two O6000W motors                                           |63.0     |19.0     |
|Left for frame, electronics, cameras, CO2, plants and power |12.0     |8.0      |
|Limit (wet) / target (dry)                                  |75.0     |27.0     |

MECH-005[Process]{Blaze S}: Any ITAR or EAR-99 hardware shall be stored securely behind two digital locks.
> VERIFACTION: Verify that no phyical keys are required (optional backup is ok) to unlock access to hardware.


MECH-007[Process]{Blaze S}: Strong Box shall have not straight path into electronics enclosures and expoy coatings to keep dust from senetive areas (e.g. optics, electronics, and moving parts) 

MECH-008[Strength]{Arjun S}: Strong Box shall stop over a distance of at least TODO mm during a 45 meters/sec impact, using the motor casings, other crush material and/or lunar soil.
> VERIFACTION: Hand calculations and impact simulation, then the 333 ft drop test
> NOTE: Average deceleration from 45 meters/sec is ~10300 g over 10 mm, ~1030 g over 100 mm, and ~344 g over 300 mm.

<br><br>


### 3.3	Software Requirements (SOFT-###)
SOFT-001[UX]{Blaze S}: The majority of the Strong Box CONOPS software shall be written on Python 3.14 with key performance loops written in Assembly or C (no C++ allowed) only if 100% required.
> VERIFACTION: TODO

SOFT-002[Process]{}: The primary copy of all Strong Box mission control and embedded software shall be open source and stored in the [Software](TODO) folder, inside the [Sol-X-LLC/StrongBox](https://github.com/Sol-X-LLC/StrongBox/) GitHub.
> VERIFACTION: Review all software licenses allow for open source release and are stored in at https://github.com/Sol-X-LLC/StrongBox

SOFT-003[Process]{Blaze S}: Any ITAR software or hardware documentation shall be stored in a AWS GovCloud git repo.
> VERIFACTION: TODO

<br><br>


<a id="sec-3-4-interface" name="sec-3-4-interface"></a>
### 3.4	Interface Requirements (INTE-###)
INTE-001[Strength]{Blaze S}: Strong Box shall interface with the Falcon 9 and/or Starship using their TODO interface.
> VERIFACTION: TODO

<br><br>


<a id="sec-4-non-functional" name="sec-4-non-functional"></a>
### 4	Non-Functional Requirements
Non-Functional requirements are quality constraints that the system must satisfy according to the project contract. They are also called non-behavioral requirements. They deal with issues like: Portability, Security, Maintainability, Reliability, Scalability, Performance, and Reusability.

<a id="sec-4-1-system-attributes" name="sec-4-1-system-attributes"></a>
### 4.1	System Attributes Requirements (SYSA-###)
SYSA-001[Testing]{Blaze S}: Strong Box integration and unit tests shall provide test reports demonstrating requirement validation (not verification) with the following strict acceptance criteria outlined: TODO
> VERIFACTION: TODO

SYSA-002[Schedule]{Blaze S}: The high level Strong Box CONOPS shall be; sit 100% off on Earth for 1 month during payload intregation with remove before flight rad tag, sit dormant (99% off) while on launch and flying towards the Moon,
power on for full system check within 60 seconds of separation from support spacecraft, start Mission Elapse Time (MET) clock now, TODO
> VERIFACTION: TODO

SYSA-003[UX]{Blaze S}: All values shall be designed to three significant digits (e.g. 3.14), displayed with six significant digits (e.g. 14758 m/s), and never rounded mid calculation.
> VERIFICATION: Check Python & C code for the round() function, and verify  that all design documents use three significant digits.

<br><br>


<a id="sec-4-2-project-management" name="sec-4-2-project-management"></a>
### 4.2	Project Management Requirements (PROJ-###)
PROJ-001[Process]{Blaze S}: The Strong Box product shall use GitHub Issues and Linear to track feature development. 
> VERIFACTION: TODO

PROJ-002[Schedule]{Blaze S}: All hardware purchases shall have a lead time of less then 14 days and use two-day or faster shipping.
> VERIFACTION: TODO

PROJ-003[Process]{Blaze S}: All product communication shall be through the "Sol-X" Slack
> VERIFACTION: TODO

<br><br>


<a id="sec-4-3-regulatory" name="sec-4-3-regulatory"></a>
### 4.3	Regulatory / Approbation Requirements (REGU-###)
REGU-001[Process]{Blaze S}: Strong Box shall be a product of Sol-X LLC sold via www.solx.space (TODO)
> VERIFACTION: TODO

REGU-002[Safety]{Blaze S}: Evidence of compliance may include reports, certifications, declarations, laboratory test records, safety analyses, or manufacturer documentation. **Resolved (fork, 2026-12-01):** see docs/process/REGU-002.md.
> VERIFACTION: TODO

REGU-003[Safety]{Blaze S}: Strong Box shall land no closer then TODO meters from any Apollo heritage site.
> VERIFACTION: TODO

<br><br>


<a id="sec-4-4-certifications" name="sec-4-4-certifications"></a>
### 4.4	Certifications Requirements (CERT-###)
CERT-001[Process]{Blaze S}: FCC, NOAA, NASA TODO
> VERIFACTION: TODO

<br><br>


<a id="sec-5-reference-documents" name="sec-5-reference-documents"></a>
### 5	Reference & Support Documents 
1. How to [create tables in Markdown](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/organizing-information-with-tables)
2. To view SQLite database TODO.db copy of this 999-0001 document use the following SQL statements:
* SELECT * FROM  "Requirements" WHERE "note" LIKE '%See%' ORDER BY "id" ASC LIMIT 300 OFFSET 0;
