from __future__ import annotations
import os, sqlite3, json, csv, io
from types import SimpleNamespace
from contextlib import contextmanager
from datetime import date,datetime,timezone
from pathlib import Path
from cryptography.fernet import Fernet
from engine import *
class Answer(dict):
    def model_dump(self):
        return dict(self)
catalog={}
NEWS_SNAPSHOT = {"730890": {"mode": "live", "provider": "Google News", "query": "US steel imports", "items": [{"title": "The U.S. steel trade deficit totaled 200 million metric tons over 10 years - Opportimes", "link": "https://news.google.com/rss/articles/CBMipwFBVV95cUxOV1ZCV0VjWmFzOVEzcHFJcEZLN3lycFgxMGp5Q0xVcWV3Ukw3bk9oeW5rRXR1eUN5UkRhV1FUcDFUcTd4cllHYmFxbmR1QzBJNElRU1BJUkJwR2NGUF91NUh4ZkFjNTRaWWU5MS10ZVdoQ21WelRoQktpZzN5YUwtMlFSVEFEUUVKWHJmTTRxSUYxT3lyYk4zVWMyTzlZcWM1LWNiaEtVNA?oc=5", "source": "Opportimes", "date": "Sat, 12 Dec 2026 03:23:07 GMT"}, {"title": "Steel Imports Up 3.4% In August vs. July - American Iron and Steel Institute", "link": "https://news.google.com/rss/articles/CBMieEFVX3lxTE16LVUtVkJLRVpEYWlkLVZMeUI4ZW5VNEJocm9tMk5sVlF4WGwtRi0yUnpsV0RpMDduQnd5UDI4RHhsMElWdy14MGc3TGpsek1qRGhzY2E1dlFxdXFMQktVR0pmNC1LZ1E5a2pNR2xTbk9uOHZhMTNpRw?oc=5", "source": "American Iron and Steel Institute", "date": "Thu, 24 Sep 2026 07:00:00 GMT"}, {"title": "The US reduced its steel imports by 11% m/m in October - GMK Center", "link": "https://news.google.com/rss/articles/CBMiiAFBVV95cUxPVFdNWlpfTlhia1JKdmJPRkhvT011a2MxbHB4c0VCNUd1LTBpWHR5WS1pYTlLQ0FTUGdHamI4MlZxNkE5WWItVkI0cE9vQm5rdGV1ZnB6bnVMeVVCQ0hXNXBXOVA2cFRqNHhEc2VkZzhSeWFfOXdtX1p3YmgwNnFXUGpVODBDS2sw0gGOAUFVX3lxTFBpWHdCV1I1UzF3SnRmN0NldDBhNGVPYzNXVWVobEVzUjBuZ1ZlUnAzQlVJUTUxUjExazZYLUNsdldfQ2dWckhkQ1VyMXhqb0N5V2hObzJpX0lkcjlIZWt2LWZ1OUF0LTd0Z3RENi1heWpCdThHeS1aRUNCT3l1RnBhMVUxMVFlSDhvVnp3eFE?oc=5", "source": "GMK Center", "date": "Thu, 26 Nov 2026 13:22:17 GMT"}, {"title": "3 Steel Stocks for 2027 as Tariffs and U.S. Demand Shape the Outlook - Nasdaq", "link": "https://news.google.com/rss/articles/CBMikAFBVV95cUxQNTF4V3BfYTVlcFlXem1vaEYtUnUyNU1Dd1Z2dEJ2V19aY3A4el9tQU5yRWROdUdPM1BXQ0pyVndWOUFSX21xRU04NUFOMEN1d1lYbDBuWnFPS05HYjlGZGRjWm9BN2ZaNkdockhfeF81UFpRXzFLWXRlZHg2QjBGamdJVjVFZDJxTXNhcFpibF8?oc=5", "source": "Nasdaq", "date": "Fri, 11 Dec 2026 13:14:00 GMT"}, {"title": "U.S. steel supply crunch puts imports back in play - The Fabricator", "link": "https://news.google.com/rss/articles/CBMiswFBVV95cUxOSnZ6amxhNFhpTXlPUWMyQ252UHNfZUFJbkJVcVBDNWc4QlgzUThXLUE0LU0yd2ZVMEJLRDc5aERvNTlpTHhHRkV5ZWNEVmsxbXE3XzZ6a1BSc1NkWVlIcFA2QWs1WVg1WlVSM0tZTjJxSHBOMUZkeWZHM1J1Z0x5S0ppX3dxUmxrY2hQM2gxWUU3bzUzd0tOLWVwaG41aWFPN2JVT1gwOWpVV1d3Rm9uYUxXQQ?oc=5", "source": "The Fabricator", "date": "Thu, 20 Aug 2026 07:00:00 GMT"}, {"title": "Turkish executive decries Chinese steel imports - Recycling Today", "link": "https://news.google.com/rss/articles/CBMipAFBVV95cUxPcmNDOG1ycU5YNUFYXzBmX3AxVXFFdWN4TXpSQUd5OTV6Q2VXWXJhMzBhWmU0ZHZLOUszdUN1eklzZ1VVMW1WZlE1a01nSnVSdHdsaW9KbGl4VHphRERJMmRMUC1YTVdJd0tIVnRxMGFGVTJfbE8xbDdWdkVfZ3ZYWDFzTl8zVjV6cUJvbjd6WXRjZXZlckZ6Q0F2eUc3bmJqQ0c3bQ?oc=5", "source": "Recycling Today", "date": "Wed, 09 Dec 2026 01:24:00 GMT"}], "at": "2026-12-13T17:49:37.093624+00:00"}, "853710": {"mode": "live", "provider": "Google News", "query": "US electrical equipment imports", "items": [{"title": "Executive Order Restricts U.S. Imports of Certain Bulk-Power System Equipment - Orrick", "link": "https://news.google.com/rss/articles/CBMiugFBVV95cUxOUTUyMVNhaFAtaml3SFZ6Mmx6VjI4bkJobG1Jbkp4T3ZLUGJtUlVrTWJuVlZfQ3Bxb0dzcDh6b3ozdHllQWpaVUFxdTl6cW9aZEw4RVFyZ1NkdGxKaW1VeHBsREtpdGFVd0puQ2syS3ZVb0llU1lrMXZxM0JKUXR3MkI0bWpHc1ZkX3I0ZFFxS0IzcGxmXzhoUWZscG9FRkI3NU0zZUx3SDdJeVdEVDQ1Zkp6dGJmamtGbFE?oc=5", "source": "Orrick", "date": "Tue, 01 Sep 2026 07:00:00 GMT"}, {"title": "Electric System Equipment Imports from Some Countries Prohibited - Sandler, Travis & Rosenberg, P.A.", "link": "https://news.google.com/rss/articles/CBMizwFBVV95cUxQQkFzcWFzbnhIb2NCT3RtUXg2c2puRGpLSDN5dVVjRHFBY0pXU2ZMOUFQX3lqRUVNNkFNa19wTFVvNy1Hc1dWbFUwN2NMTm5Vd1RmdkU1SlNKZGR6d1A3OTJsNWxwazF4SEZZSmdseTJNQVpuRXMzRkFTQkwyMU1FZWJ0RVF3WklOcFV4aXhVWmF5MXV3RzZnUGhJZEd2T2d5VGdfUWh3VEVxRFV2bC0tUUV4WUQyNGJkMTdQWVNXcGNBMF8yTTc1ZU8wMDRxYVU?oc=5", "source": "Sandler, Travis & Rosenberg, P.A.", "date": "Fri, 28 Aug 2026 07:00:00 GMT"}, {"title": "Europe is selling more into the US AI build-out, but losing market share - ING Think", "link": "https://news.google.com/rss/articles/CBMipwFBVV95cUxQcTNMcnIxZGllTnI3OTh2NWdtUVZWbmRLenF0b2xoeW0wUVNVQUhXUDZ2aTI3R3B1elcwdVJRTEU0ejFrUG9XVnBKajU0NmZKcW1zUGpJZTU0ZllUQVZRM0tMenNjV0kwbkJlVGZEQXhHVW9CazM1SE80eTJCdGx1MUVkLTRnMlV1Ujc1T01vZ3lTaHFqVVJsX0UzZkhBbXhIS0NCcU04QQ?oc=5", "source": "ING Think", "date": "Tue, 10 Nov 2026 08:00:00 GMT"}, {"title": "Battery storage set to be the most affected segment under the US order on Chinese electrical equipment - Review Energy", "link": "https://news.google.com/rss/articles/CBMi4AFBVV95cUxOWGZnRk5HRkJMTU5RaXBPakNtMlBJYmt2eExpeTVMN1g1VGpjX0VJRWJVNVc4TTlXazFjejltbm1DdFdJQ0VTVHo3OVNvc2IycmZqdkFaT0NVSGtGRWhMamh6ZWI5QnRCMnZJd2ctU2p4bmdpUVREdWFMWkNRWlU1cjZZeVNTQ09DVENvRDZkSDZSbmEwUDVmY0dFdU9KcnZINFViWDEyOUp1RWN4aTBTcUNqVk5GSmVoSnR6bGh4eWpoajBLR3N2V0JYTnYzUnpNMGtIb2VqSnhUT0xGN2lCbw?oc=5", "source": "Review Energy", "date": "Tue, 13 Oct 2026 22:16:05 GMT"}, {"title": "Trump Restricts Import of Bulk Power System Equipment - RTO Insider", "link": "https://news.google.com/rss/articles/CBMikgFBVV95cUxNOEJtcTdHTXFQNG9IX2FCUHRtN0Qyd052Q3FRdEMzdTk5TFN2OGZWNnN3eTJGSldZdllOUHVIRlNqdnYxaWdVRW9PS1pteUFvZE4wUFpvYlExVEZiUk1tdEdwOTZwUFE1TEVXQWZYajM3ajhhTTBuQUk4ZG5uMXVrNzJxTndaSmQzWGdBQlRoSFR1UQ?oc=5", "source": "RTO Insider", "date": "Thu, 27 Aug 2026 07:00:00 GMT"}, {"title": "Imports mute AI's boost to GDP - Axios", "link": "https://news.google.com/rss/articles/CBMiYkFVX3lxTFBLTW5nWnlORmVROVY0SnRfUFRGXzJZcVhyOERfQURwNzlTYUQwSF9wWk1LNU5MT3pVOWVCLXlkSENJTVAyamdyN0psVGZUdE1KWXlYY05CSkY4eU9HMHRJTVh3?oc=5", "source": "Axios", "date": "Tue, 28 Jul 2026 07:00:00 GMT"}], "at": "2026-12-13T17:50:20.863061+00:00"}, "842810": {"mode": "live", "provider": "Google News", "query": "US elevator imports", "items": [{"title": "US goods trade deficit deteriorates further as AI helps to lift imports to record high - Reuters", "link": "https://news.google.com/rss/articles/CBMilAFBVV95cUxPOUhkOFctdmNWVmE4V25NYVFPXy1fbmpLZnJubGRnZDZQVkk1alZaNE1hMjNJMkVxMFY5aFZVclJnTmM5WkhEVjM0OUFlMEVXc2pLX3VGMzBZOVFuZ0JqWHFTWWROTmY5dkFzMDdSTFR4THE2WEt6dmd6ZVVob1kwOFdyUHpvaVZndmExTTEtbG80VVN4?oc=5", "source": "Reuters", "date": "Fri, 27 Nov 2026 08:00:00 GMT"}, {"title": "Trump faces backlash from Republicans over plan to lift tariffs on beef imports - The Guardian", "link": "https://news.google.com/rss/articles/CBMilwFBVV95cUxObllXeVE3REdnS3BPN3QtcUlwcnhfMV9iT1VsajhwX3hYOFhJNXRrdWFYT1ZvTmRUNks0VkpiNWJMRnRmbnkzT1dYTzZkYktTYjNNTzJNRTRrMUNlQWlTWl9xc2g1THpqYm9KWUJ1TVdLUDE0ZHhVQlh3WmRpNW1jLUlNOVl3TjRpeGZVTWR3OEMzZU81S3o0?oc=5", "source": "The Guardian", "date": "Tue, 25 Aug 2026 07:00:00 GMT"}, {"title": "U.S. lifts ban on cattle imports from Mexico - upi", "link": "https://news.google.com/rss/articles/CBMifEFVX3lxTFBJQlZoVkMxS2lkTWRtcWc5UGVpeUlJVldmbUVkRW1wZUtQZUhfYkd6SjlMNnJ3NHI2WHRCQ3FYRF9QYUtDYXR1cC15TVVMNW9NaUgxdUpLenA0Tl9NT1ROMjJNamdqMDI3M2pQMHhWY0I0SFl1bkpBZTl2WFjSAYIBQVVfeXFMUHVfM0lxdzIzR0R0eGNqc0VKS01ranI0MEdXTnlBNXdzZkQySFhUb1c4VFhzN3pDanBTUktHeTFsQVg4UW13bFZETzBUSnpwemVUVlhhbFI2QTJNRDVHMVFHRzBCeVluekJMaFlLbVdxOWtkQ2VHanFaTUMxVi1nOTY3Zw?oc=5", "source": "upi", "date": "Sat, 25 Jul 2026 07:00:00 GMT"}, {"title": "Trump temporarily lifts tariffs on ground beef imports - Anadolu Ajansı", "link": "https://news.google.com/rss/articles/CBMinAFBVV95cUxPWDhRdU1WSWhQNmQySXZDMkE3MGNDYVd0VGFUMFRXWmF2cVV1alY2T3JrQ3V2aGRJOHhRVktzb1RBb3BITWRDVHNPNEhLbk5aT0hySUtiMGg5TGJwZG9FQldtQjZSQ2xSVG1lQy1oR3R1cE1KRUE5dVo2YkpQY3N6VXhTQW9fanNIUmNsRk84aTVyeTE0SjZpMkVEVDg?oc=5", "source": "Anadolu Ajansı", "date": "Sat, 22 Aug 2026 07:00:00 GMT"}, {"title": "Colombia lifts ban on U.S. pork offal, swine genetics imports - National Hog Farmer", "link": "https://news.google.com/rss/articles/CBMiqAFBVV95cUxOSHpCaF8yOEIxS2w2VXhYcERmTGlvYlVWc3VEaWN6c3h6eXQ4cjVRUGVFWEQxR2pyREM2eEhoRjZEV0ZYLTFIOHdPS0RtcVhMWjNtS2I4enc1SjhWZVc3RWJVN0NidzNFQ3RkODJRVmpvd2p4R2lnMmxudk5uZDcxbmM3NHZBZ1JtY2IzY1F6bTFrM1hfRGszNkdGQ0d4ZlVxU1QweVJscVo?oc=5", "source": "National Hog Farmer", "date": "Fri, 17 Jul 2026 07:00:00 GMT"}, {"title": "US Lifts Sanctions on Russian Diesel for Six Months After Trump-Putin Call - Ship & Bunker", "link": "https://news.google.com/rss/articles/CBMiugFBVV95cUxOQThPckZ5UzdaY2sxUlhPUzFPcjhseUZYVE5qb0JtMVV5bWh0eUxWX3Npb2Z1NktKYUVfZDE2WHJGTFRyaGVydXVvUV9sZnFlQlloMGVOdjVZUkRmYm95SG9GYUpsV2xwTVhxNkFRbUNvU19jcW82LVBzcDBFaWRvSXhhUE5aREg4d3hoWnNmNnpXUmUwSEtnWHJIUFNtbUdVQ05FcThXSTRFeXh5cFYwZFBtYmkta0dtNEE?oc=5", "source": "Ship & Bunker", "date": "Fri, 09 Oct 2026 07:00:00 GMT"}], "at": "2026-12-13T17:50:13.611734+00:00"}, "848180": {"mode": "live", "provider": "Google News", "query": "US industrial valve imports", "items": [{"title": "Air Release Valves Market To 2035: Data Center Cooling Demand Supports 5–7% CAGR - News and Statistics - IndexBox", "link": "https://news.google.com/rss/articles/CBMitgFBVV95cUxQdHhVRUtjWnBqSkpYOUhhT3lWa2RockVCXzJFRjFrN0F4dzMwVDRPNVRiYkF5YThOck43b0Z1SGRHeVNYWTNZRUQxTFVyM2tqbXM4aHdlY3NKT3phMm5MVXhHdGVGT19IS01pXzhFMThQNzNoWHpjTExXNk1reW1LMEpJOFc1Y0RBRTNEU3BPaDRaOXFEM2k5RmRYbXdNRVg4RFExQjBNUW9jd0tVbmNwYkZHM2sydw?oc=5", "source": "IndexBox", "date": "Sat, 12 Dec 2026 12:31:06 GMT"}, {"title": "House passes bill to ban US imports of Chinese autos - The Standard (HK)", "link": "https://news.google.com/rss/articles/CBMipwFBVV95cUxNTVoyZ2lsVVowNjI5U05yTU5waEMybm9vell0bUN0bVdkUldmT3BldzFsWHhNRGVOZ1RUOW9iMXRpenJLSTgxX1ZTVG5ZTDNmNElpR1pFb2hTeWRVcm1JVjFMOGxMSWlnbngycVVpUFpNTG9iQVNaRkpFVmhXNkdvbDlWWnZhR3djWE4zd1lWU1hncmVTdWxJQWhIeUlnM1pfZW9uQm91SQ?oc=5", "source": "The Standard (HK)", "date": "Thu, 10 Dec 2026 11:18:39 GMT"}, {"title": "Steam Frame is Poised for Launch as Units Begin Reaching the US - Road to VR", "link": "https://news.google.com/rss/articles/CBMia0FVX3lxTFBMTHVRSEN1dWdhN2licUF0VTA2SmdvdExFc3hGNng5dUFkZHFQR21NajVpWWk3a0VaVzc4dUFQV196YXlxQ2RScmxOSVM4QzBLa01OOWJHOWFfRjRxUUdtM3ZkTWtFTU80a2dv?oc=5", "source": "Road to VR", "date": "Fri, 12 Jun 2026 07:00:00 GMT"}, {"title": "The trade deficit fell in June, but remains high - Marketplace.org", "link": "https://news.google.com/rss/articles/CBMilwFBVV95cUxQOGliSzA0YWMzcUZOdDJJbldnX0hKc0ZUd2hDNTVUUUJ4MmFLWlRpTXNYWmdIWUhQWXA3a2tXUGx2amZnRVpkLXJkV0gyNkEzNjdKSjJDanhBeHNITl92TWdndll0V0RseUZza1I2VnZjOTNTZnI0QlNOQUsydDFnSjJrYTNkU1drNkFxNDhlQnl1TXdYUi1F?oc=5", "source": "Marketplace.org", "date": "Tue, 28 Jul 2026 07:00:00 GMT"}, {"title": "Steam Machine Incoming? Valve Imports Thousands of 'Game Consoles' Into the US - PCMag", "link": "https://news.google.com/rss/articles/CBMioAFBVV95cUxPeDNNN1JFT2Y3MXZBQ2phRkh0OF9kUENRVTlYbTdna3JUeTVEcmNCdnpoWURsRmRWRUstdzJxR0JMWGszR1ZUM214dXZ3Tk9aT05nVklQa2JtUy1tWlFOTHlkdFhidmh1cEVhN3J5T3BzVmZLbElfeFdrRng4aWNmbXJyRkYzSmJqeHQwbEdLZWh2MGI4d2FEMncxMmQ4eWxo?oc=5", "source": "PCMag", "date": "Tue, 05 May 2026 07:00:00 GMT"}, {"title": "The US-EU Trade Agreement Goes Live July 1: What Importers Need to Know - Flexport", "link": "https://news.google.com/rss/articles/CBMiqAFBVV95cUxPM3V5Q0lUcnRqUjdHNEdOTXV3bGpWaU5EZ1hIdW5zSGtLU1NhY1JQN1E0UXNoY1Jpa3pVX2t6MHNYMktsTkhHYjV1N2tJX1FGZUlybkd2ZzByaFptQkJiZTdCZkh3WmtMTEhVaHBWZXZoNEo3eFFpZzA2ejlyck1FS2dtQi1QTVJLQnF1Zm1vbGdwb2NJaEJ5WWpDTmtrUnVkZmpkSUxNQ20?oc=5", "source": "Flexport", "date": "Tue, 30 Jun 2026 07:00:00 GMT"}], "at": "2026-12-13T17:50:26.208584+00:00"}, "841583": {"mode": "live", "provider": "Google News", "query": "US HVAC equipment imports", "items": [{"title": "New Tariffs Could Increase HVAC Equipment and Components Costs - ACHR News", "link": "https://news.google.com/rss/articles/CBMipgFBVV95cUxOVVhPSXRJZEpFZi1mYkZ4bldOLXJrbWNKbmczWjAzR1I1ekNSS2VXYkhKREVtODJzZ29UeWctRU50QllWMlA3YmpESUUwTzdHUi1CQWgtMHhGdFNVN2dBczYxRnhscmxlbUFxM21fb1ZBenNhZm5PTzNGMVVLbGIzVk50MUFhYU1XQTYzYWNTVVJneDNmdWo5TU1zV3hlTWc5Y21RUXBR?oc=5", "source": "ACHR News", "date": "Wed, 29 Jul 2026 07:00:00 GMT"}, {"title": "Trump tweaks steel, aluminum, copper tariffs, impacting some HVAC units - Facilities Dive", "link": "https://news.google.com/rss/articles/CBMisgFBVV95cUxOSVZrdWRqeTNWZnVCNzE4N3h0R25WN2NVX1Bjc2hhNWNzRXRlUDB5bUwzVDZvY29JVXhHbWVONm54c2Y4OFpwTjItMXZDdDgwMERJTV9EVU54UXpreDRUcXpSa09JY2llVmpRYXBEU3JiMGkwcXp0b3lhMkxPRFpJMHR5VzBLMVY4VHhqVXFxMzhZLThKY1NENkJKWklfVktycm5HeUlZdXZzU3ZUX04tTTZR?oc=5", "source": "Facilities Dive", "date": "Thu, 04 Jun 2026 07:00:00 GMT"}, {"title": "President Trump Reduces Section 232 Tariffs on Certain Agricultural, Mobile Industrial, and HVAC Equipment [UPDATED June 5, 2026 with CSMS Instructions] - JD Supra", "link": "https://news.google.com/rss/articles/CBMihAFBVV95cUxNX2JTMUxkTzU3THRuUjFHT1d3eVRHMkN1dVJmUS05Q1NiaFBydU9Od1FmaThXVjNubDhuLW1FZlVZSEc0UUxMOWk5aTlXdmFnQXlaLTBkUUFjX2F6bUNXYlYzZEg4ZGw1NkZZcmxvSlNwdk5mSURYRV95MzRWVzUycUNXZUw?oc=5", "source": "JD Supra", "date": "Mon, 08 Jun 2026 07:00:00 GMT"}, {"title": "After court nixed Trump's import surcharge, US tariffs on 60 countries could raise HVAC costs - The Cool Down", "link": "https://news.google.com/rss/articles/CBMigAFBVV95cUxOWV9sakprbFotTTM1VF85UWxLUDNfemJzdUNYd1g1ZkpXRkEtaDEtMDNETkxkeFNQSG5VN0s3TFlHYmFWYnV6aXFSSWFxZlZ6MXNSQ1Z5NC1Bc19CdmlQekZNb2pXZy1FY2xOOHhWTTd4U0NPemFZaUtabm1DbzdZWQ?oc=5", "source": "The Cool Down", "date": "Mon, 03 Aug 2026 07:00:00 GMT"}, {"title": "Trump Tariff Change Could Make Air Conditioner Repairs, Replacements More Expensive Just As Summer Heat Arrives - Yahoo Finance", "link": "https://news.google.com/rss/articles/CBMimgFBVV95cUxOeGxIZjQ0cDlRcVJrOHRaUmNvdUZQMkpIa1hSYzVsMzQxTUNuaThzcG9VWVE2eVZKY1ltR2hzMTNNVUVFbGFNUXNsNGp5WGtpZlVVNEtPeEJsZXg2cjVyQWI3TjFmUG9FTF9OcnExUjQ2bGI1NDRBRng0YVg5Q2x6RTQ2eUZ1M3FSd0Z2bDF4eG5HajBfX1o4c0F3?oc=5", "source": "Yahoo Finance", "date": "Tue, 02 Jun 2026 07:00:00 GMT"}, {"title": "Trump rolls back tariffs on farm equipment, HVAC systems - The Center Square", "link": "https://news.google.com/rss/articles/CBMilAFBVV95cUxQZVhwVThJQVZ4SXRiTHVpdlViT0tTZ2c4TlBYVHVrLWp3R04tbWtCc210VTc5QkFXWFVxSTlNZHFNckNqOEk5X19CSDZzNnV2a1Fka1ZUdDZTR3pTaFpnZ2ptdnNVVDY5SUV3VEIzYkF5eHhkRVIwZzJjRm5kRFIwbWlOaGw3SFEtN0dXOFZSSVZXTkxt0gGaAUFVX3lxTE1CS0V0bF9NcTZwZ1lRcUFjTGE1S3ZEMHdQWUY4dzYtZ3NEOF82NHdvRW85QTdLcWc2UF90M20xWkZ2U0J5Q3J6NHRmcU9kZHhaNk8wRURDaDV5b0Y2N2k1dW1yZTdMUGNUaTE5Z2NzZUtiNEZGb3hsN0lwam1aYjZaSzBrOVlIdUpybzkxc0luM0hlMWVFRGJjREE?oc=5", "source": "The Center Square", "date": "Tue, 02 Jun 2026 07:00:00 GMT"}], "at": "2026-12-13T17:50:06.344306+00:00"}}
ROOT = Path(__file__).resolve().parent
DB = Path(os.getenv('BIDSIGHT_DB', ROOT/'demo.sqlite'))
KEYFILE = DB.with_suffix('.key')
if not KEYFILE.exists():
    KEYFILE.write_bytes(Fernet.generate_key())
vault = Fernet(KEYFILE.read_bytes())


def decode(record):
    return json.loads(vault.decrypt(record))


MODEL = 'deepseek-flash'
@contextmanager
def database():
    connection = sqlite3.connect(DB, timeout=8)
    try:
        with connection:
            connection.execute('begin immediate')
            yield connection
    finally:
        connection.close()


def save(connection,task,bump=True):
    if bump:
        task['version'] += 1
    connection.execute('insert or replace into projects values (?,?)', (task['id'], vault.encrypt(json.dumps(task).encode())))


def get_task(connection, identifier):
    record = connection.execute('select body from projects where id=?',(identifier,)).fetchone()
    if not record:
        raise HTTPException(404,'任务不存在')
    return decode(record[0])


with database() as initial:
    initial.execute('create table if not exists projects(id text primary key,body text)')
    initial.execute('create table if not exists accounts(uid integer primary key,token text unique,balance integer)')
    initial.execute('create table if not exists orders(buyer integer,task text,miner integer,hs text,price integer,share integer,reserve integer,at text,primary key(buyer,task,miner,hs))')
    columns=[row[1] for row in initial.execute('pragma table_info(orders)')]
    if 'key' not in columns:
        initial.execute('alter table orders add column key text')
        initial.execute('create unique index orders_key on orders(buyer,key)')
        for identifier,body in initial.execute('select id,body from projects').fetchall():
            for entry in decode(body)['entries']:
                for item in entry['predictions']:
                    initial.execute('update orders set key=? where task=? and miner=? and hs=? and key is null',
                                    (lead_key(identifier,entry['uid'],item['hs'],entry['salt']),identifier,entry['uid'],item['hs']))
    initial.execute('create table if not exists validators(name text primary key,seed blob)')
    for node in STAKES:
        initial.execute('insert or ignore into validators values (?,?)',(node,vault.encrypt(os.urandom(32))))
    keys = {name:Ed25519PrivateKey.from_private_bytes(vault.decrypt(seed))
            for name,seed in initial.execute('select name,seed from validators')}
    if not initial.execute('select count(*) from projects').fetchone()[0]:
        for keyword in ('HVAC','Elevator','Electrical','Valve'):
            awards(keyword)
        for index in range(len(PROJECTS)):
            sample = create_task(1001+index,index,keys)
            if index>=2:
                award(sample)
            save(initial,sample)


    initial.execute("insert or ignore into accounts values(100,'demo',500)")
def visible(task,uid):
    result={key:value for key,value in task.items() if key not in ('entries','template','draft','reports','winner','owner','real')}
    result['candidates']=candidates(task)
    if task['stage'] in ('awarded','pending','settled','void'):
        result['winner']=task['winner']
    result['canAdvance']=task.get('owner',100)==uid
    result['participants']=len(task['entries'])
    result['mine']=next((entry for entry in task['entries'] if entry['uid']==uid),None)
    result['proofs']=[dict(uid=entry['uid'],proof=entry['proof'],at=entry['at'],
                           signatures=entry['signatures']) for entry in task['entries']]
    if task['stage'] in ('settled','void') and 'results' in task:
        result.update(winner=task['winner'],revealed=task['entries'])
    return result


def price(stats):
    return 20 if stats['total'] and stats['hits']/stats['total']>=.60 else 10


def find_lead(tasks, key, uid):
    for task in tasks:
        if task['stage']!='awarded':
            continue
        for entry in task['entries']:
            if entry['uid']==uid:
                continue
            for item in entry['predictions']:
                if lead_key(task['id'], entry['uid'], item['hs'], entry['salt'])==key:
                    return task, entry, item
    raise HTTPException(404,'线索不存在或已下架')


def deliver(task, entry, item, price, bought):
    goods = next(row for row in task['boq'] if row['hs']==item['hs'])
    return dict(key=lead_key(task['id'], entry['uid'], item['hs'], entry['salt']), task=task['id'], uid=entry['uid'],
                hs=item['hs'], sector=sector(item['hs']), tier=item['tier'], p=item['p'], price=price, bought=bought,
                winner=task['winner'], bidder=entry.get('bidder'), at=entry['at'], note=entry.get('note',''),
                name=goods['name'], quantity=goods['quantity'], unit=goods['unit'],
                contact=f"procurement+{task['id'].lower()}@example.com")



def unlock(key:str, request:Request, payload:dict):
    buyer=request.state.uid
    with database() as connection:
        tasks=[decode(row[0]) for row in connection.execute('select body from projects')]
        found=next(((task,entry,item) for task in tasks for entry in task['entries'] for item in entry['predictions']
                    if lead_key(task['id'],entry['uid'],item['hs'],entry['salt'])==key),None)
        require(found,'线索不存在或已下架')
        require(found[0]['stage']=='awarded','线索已下架')
        task, entry, item = found
        miner, hs = entry['uid'], item['hs']
        identifier = task['id']
        require(buyer!=miner,'不能购买自己的预测')
        cost=price(next(row for row in standings(tasks) if row['uid']==miner))
        require(payload.get('price')==cost,'价格已更新，请刷新')
        order=(key,buyer,identifier,miner,hs,cost,cost*7//10,cost*3//10,now().isoformat())
        inserted=connection.execute('insert or ignore into orders(key,buyer,task,miner,hs,price,share,reserve,at) values(?,?,?,?,?,?,?,?,?)',order)
        if inserted.rowcount:
            updated=connection.execute('update accounts set balance=balance-? where uid=? and balance>=?',(cost,buyer,cost))
            require(updated.rowcount==1,'积分不足')
    return {'unlocked':True}



def state(request:Request):
    uid=request.state.uid
    with database() as connection:
        tasks=[decode(row[0]) for row in connection.execute('select body from projects order by id desc')]
        orders={(task,miner,hs):cost for task,miner,hs,cost in connection.execute(
            'select task,miner,hs,price from orders where buyer=?',(uid,))}
        by_id={task['id']:task for task in tasks}
        purchases=[]
        for key,identifier,miner,hs,cost,at in connection.execute('select key,task,miner,hs,price,at from orders where buyer=? order by at desc',(uid,)):
            task=by_id[identifier]
            entry=next(entry for entry in task['entries'] if entry['uid']==miner)
            item=next(item for item in entry['predictions'] if item['hs']==hs)
            purchases.append(deliver(task, entry, item, cost, at))
            orders[(identifier,miner,hs)]=cost
        balance=connection.execute('select balance from accounts where uid=?',(uid,)).fetchone()[0]
        income=connection.execute('select coalesce(sum(share),0) from orders where miner=?',(uid,)).fetchone()[0]
    miners=standings(tasks)
    prices={row['uid']:price(row) for row in miners}
    leads=[]
    for task in tasks:
        if task['stage']!='awarded':
            continue
        for entry in task['entries']:
            if entry['uid']==uid:
                continue
            for item in entry['predictions']:
                code=item['hs']
                purchased=orders.get((task['id'],entry['uid'],code))
                lead=dict(key=lead_key(task['id'],entry['uid'],code,entry['salt']),task=task['id'],uid=entry['uid'],
                          sector=sector(code),price=purchased or prices[entry['uid']],unlocked=bool(purchased))
                if purchased:
                    lead.update(next(order for order in purchases if (order['task'],order['uid'],order['hs'])==(task['id'],entry['uid'],code)))
                leads.append(lead)
    return dict(tasks=[visible(task,uid) for task in tasks],
                miners=miners, orders=purchases, leads=leads, balance=balance, income=income,uid=uid,tiers=TIERS,model=MODEL,
                configured=bool(os.getenv('DEEPSEEK_API_KEY')),
                validators={name:key.public_key().public_bytes_raw().hex() for name,key in keys.items()},
                templates=[project[0] for project in PROJECTS])



def publish(template:int,request:Request):
    require(0<=template<len(PROJECTS),'无效项目')
    with database() as connection:
        number=1001+connection.execute('select count(*) from projects').fetchone()[0]
        task=create_task(number,template,keys)
        task['owner']=request.state.uid
        save(connection,task)
        return {'id':task['id']}


def operate(identifier:str, action:str, payload:Operation,request:Request):
    with database() as connection:
        task=get_task(connection,identifier)
        require(task['version']==payload.version,'状态已变更，请刷新页面')
        if action in ('award','verify'):
            require(task.get('owner',100)==request.state.uid,'只有任务发布者可以推进流程')
        if action=='submit':
            submit(task,request.state.uid,[item.model_dump() for item in payload.predictions],keys,payload.bidder,payload.note)
        elif action=='award':
            award(task)
        elif action=='evidence':
            require(task['stage']=='awarded','请先公布中标方')
            contract=next(row for row in catalog.values() if row['url']==task['real']['url'])
            start=date.fromisoformat(contract['details']['signed'])
            report=compare(dict(url=task['real']['url'],hs=payload.bills[0]['hs'] if payload.bills else task['boq'][0]['hs'],
                              tier='0',date=start.isoformat(),company=task['winner'],csv=payload.csv))
            require(report['amount'] is not None,'提单证据不足')
            task['bills']=[dict(bill=row['bill'],importer=row['importer'],hs=row['hs'],day=row['day'],
                                units20=row['teu']-2*row['teu']//2,units40=row['teu']//2) for row in report['rows'] if row['reason']=='匹配']
            task['billReport']=dict(total=report['amount'],at=now().isoformat(),source=task['real']['url'])
        elif action=='verify':
            settle(task,keys)
        elif action=='audit':
            require('results' in task,'暂无结算凭证')
            replay=json.loads(json.dumps(task))
            replay['stage']='pending' if task.get('wait') else 'awarded'
            settle(replay,keys)
            fields=['snapshot','nodes','rows','results','actual']
            passed=all(replay[name]==task[name] for name in fields)
            task['audit']=dict(at=now().isoformat(),passed=passed,hash=digest(replay['results']))
        else:
            raise HTTPException(404,'操作不存在')
        save(connection,task)
        return visible(task,request.state.uid)


def weights():
    with database() as connection:
        miners=standings([decode(row[0]) for row in connection.execute('select body from projects')])
    return dict(network='local',netuid=None,broadcast=False,
                uids=[miner['uid'] for miner in miners],
                weights=[miner['weight'] for miner in miners])



def offline_report(key,user):
    with database() as connection:
        row=connection.execute('select task,miner,hs,price,at from orders where buyer=? and key=?',(user.state.uid,key)).fetchone()
        require(row,'请先解锁该线索')
        identifier,miner,hs,cost,at=row
        task=get_task(connection,identifier)
    entry=next(item for item in task['entries'] if item['uid']==miner)
    item=next(value for value in entry['predictions'] if value['hs']==hs)
    goods=next(value for value in task['boq'] if value['hs']==hs)
    feed=NEWS_SNAPSHOT.get(hs,dict(mode='none',provider='',query=SECTORS[hs][1],items=[]))
    inputs=dict(project=dict(title=task['title'],state=task['state'],amount=task['amount']),winner=task['winner'],sector=sector(hs),
                item=dict(name=goods['name'],hs=hs,quantity=goods['quantity'],unit=goods['unit'],history=goods['history']),
                forecast=dict(tier=item['tier'],confidence=item['p']),
                miner=dict(uid=miner,bidder=entry.get('bidder'),note=entry.get('note','')),
                news=[dict(title=value['title'],source=value['source'],date=value['date']) for value in feed.get('items',[])])
    facts=[('项目',inputs['project']['title']),('中标需求方',task['winner']),('需求物',goods['name']),
           ('招标工程量',str(goods['quantity'])+' '+goods['unit']),('预计进口档位',item['tier']+' TEU')]
    report=dict(key=key,task=identifier,sector=sector(hs),winner=task['winner'],tier=item['tier'],p=item['p'],price=cost,
                bought=at,generated=now().isoformat(),model='offline',request='local',
                note='浏览器离线演示：依据清单、密封预测与新闻标题整理。',
                findings=[dict(text=name+'：'+value,basis='项目与清单字段') for name,value in facts],
                reasoning=[dict(step='读取清单',text='从招标清单读取项目、需求物、工程量与历史频数。'),
                           dict(step='读取预测',text='从矿工密封预测读取进口档位与置信度。'),
                           dict(step='整理结论',text='仅汇总上述已有事实，不补造额外信息。')],
                news=feed.get('items',[]),news_source=dict(provider=feed.get('provider',''),mode=feed.get('mode','none'),query=feed.get('query','')),
                project=inputs['project'],item=inputs['item'],
                miner=dict(uid=miner,bidder=entry.get('bidder'),at=entry['at'],note=entry.get('note','')),
                contact=f"procurement+{identifier.lower()}@example.com")
    report['hash']=digest(report)
    with database() as connection:
        current=get_task(connection,identifier)
        current.setdefault('reports',{})[key]=report
        save(connection,current,bump=False)
    return report

def report(key,user):
    with database() as connection:
        tasks=[decode(row[0]) for row in connection.execute('select body from projects')]
        for task in tasks:
            if key in task.get('reports',{}):
                return task['reports'][key]
    return offline_report(key,user)
def awards(keyword:str,refresh:bool=False):
    require(keyword in ('HVAC','Elevator','Electrical','Valve'),'未知品类')
    source=Path(__file__).with_name(keyword+'.json')
    cached=json.loads(source.read_text(encoding='utf-8')) if source.exists() else None
    path=Path(__file__).with_name('contract-details.json')
    details=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    if cached:
        for row in cached['rows']:
            row['details']=details.get(row['url'])
    if cached and not refresh:
        catalog.update({row['url']:row for row in cached['rows']})
        return dict(cached,mode='snapshot')
    raise HTTPException(404,'缺少合同快照')
def canonical(name):
    return ' '.join(name.upper().split())


def inspect_bills(contract, hs, start, content):
    records={}
    decisions=[]
    total=0
    conflicts=False
    try:
        reader=csv.DictReader(io.StringIO(content.strip().lstrip('\ufeff')),strict=True)
        required={'bill','importer','hs','arrival','units20','units40'}
        if not content.strip():
            return [],0,False
        if not required.issubset(reader.fieldnames or []) or len(set(reader.fieldnames))!=len(reader.fieldnames):
            raise ValueError()
        for item in reader:
            if None in item or any(not item[key] or not item[key].strip() for key in required):
                raise ValueError()
            bill=item['bill'].strip()
            count20,count40=int(item['units20']),int(item['units40'])
            code=item['hs'].strip().replace('.','')
            if min(count20,count40)<0 or count20+count40==0 or len(code)!=6 or not code.isdigit():
                raise ValueError()
            day=(date.fromisoformat(item['arrival'])-start).days
            teu=count20+2*count40
            importer=canonical(item['importer'])
            record=(importer,code,day,count20,count40)
            reasons=[]
            if bill in records:
                if records[bill]==record:
                    reasons.append('重复提单')
                else:
                    reasons.append('同号冲突')
                    conflicts=True
            else:
                records[bill]=record
            if importer!=canonical(contract['winner']):
                reasons.append('主体不符')
            if code!=hs:
                reasons.append('HS 不符')
            if not 0<=day<45:
                reasons.append('窗口外')
            if not reasons:
                total+=teu
            decisions.append(dict(bill=bill,importer=importer,hs=code,day=day,teu=teu,
                                  reason='、'.join(reasons) or '匹配'))
    except (ValueError,TypeError,AttributeError,KeyError,csv.Error) as error:
        raise HTTPException(422,'请检查提单 CSV 的字段、数量及日期格式') from error
    return decisions,total,conflicts



def compare(payload:dict):
    contract=catalog.get(str(payload.get('url')))
    require(contract,'请先查询合同')
    hs=str(payload.get('hs',''))
    require(len(hs)==6 and hs.isdigit(),'请选择 HS 编码')
    forecast=payload.get('tier')
    require(forecast in TIERS,'请选择预测档位')
    company=str(payload.get('company','')).strip()
    details=contract.get('details')
    consistent=bool(details and details['code']==contract['code'] and
                    canonical(details['winner'])==canonical(contract['winner']))
    try:
        signed=(details or {}).get('signed')
        start=date.fromisoformat(payload.get('date') or signed)
    except (TypeError,ValueError) as error:
        raise HTTPException(422,'缺少有效授标日期，请先核对原始公告') from error
    rows,total,conflict=inspect_bills(contract,hs,start,payload.get('csv',''))
    company_check=('一致' if canonical(company)==canonical(contract['winner']) else '冲突') if company else '未提供'
    amount=None if conflict or not total else total
    volume_check='证据不足' if amount is None else '一致' if tier(amount)==forecast else '冲突'
    source_check=('一致' if consistent else '冲突') if details else '缺少详情'
    if signed and signed!=start.isoformat():
        source_check='日期有差异'
    if conflict:
        conclusion='同号提单冲突 · 暂停判断'
    elif '冲突' in (company_check,volume_check,source_check):
        conclusion='记录存在冲突 · 需复核'
    elif amount is None or not consistent or not company or source_check!='一致':
        conclusion='证据不足 · 暂不计分'
    else:
        conclusion='字段一致 · 提单真实性和项目归属待核实'
    report=dict(code=contract['code'],source=source_check,company=company_check,volume=volume_check,
                amount=amount,hs=hs,forecast=forecast,expected=company,actual=contract['winner'],
                start=start.isoformat(),rows=rows,message=conclusion,contractHash=digest(contract),
                evidenceHash=digest(payload.get('csv','')))
    return dict(**report,hash=digest(report))


def run_cases():
    contract=awards('HVAC')['rows'][0]
    details=json.loads(Path(__file__).with_name('contract-details.json').read_text(encoding='utf8'))
    info=details.get(contract['url'],{})
    company=info.get('winner') or contract['winner']
    start=date.fromisoformat(info.get('signed') or contract['start'])
    def bill(bill_id, days, units20=0, units40=0, importer=company, hs='841583'):
        return ','.join([bill_id,'"'+importer.replace('"','""')+'"',hs,(start+timedelta(days=days)).isoformat(),str(units20),str(units40)])
    cases=[
        ('首日及第 44 日合并',bill('A',0,1,1)+'\n'+bill('B',44,0,1),5,'匹配'),
        ('提单去重',bill('A',3,1,1)+'\n'+bill('A',3,1,1),3,'重复提单'),
        ('其他进口企业',bill('A',3,2,0,importer='Other Company'),0,'主体不符'),
        ('品类错配',bill('A',3,2,0,hs='730890'),0,'HS 不符'),
        ('到港逾期',bill('A',45,2,0),0,'窗口外'),
        ('同号数量矛盾',bill('A',3,1,1)+'\n'+bill('A',3,1,2),None,'同号冲突'),
        ('无提单','',0,'证据不足')
    ]
    results=[]
    for title,content,expected,reason in cases:
        rows,count,conflict=inspect_bills({'winner':company},'841583',start,
            'bill,importer,hs,arrival,units20,units40\n'+content)
        status=rows[-1]['reason'] if rows else '证据不足'
        value=None if conflict else count
        results.append(dict(title=title,rows=rows,content=content,teu=value or None,status=status,
                            passed=value==expected and status==reason))
    return dict(cases=results,time=datetime.now(timezone.utc).isoformat())


def dispatch(path, payload):
    parts = path.split('?')[0].split('/')
    body = json.loads(payload)
    user = SimpleNamespace(state=SimpleNamespace(uid=100))
    try:
        if parts[0]=='state':
            result=state(user)
        elif parts[0]=='weights':
            result=weights()
        elif parts[0]=='publish':
            result=publish(int(parts[1]),user)
        elif parts[0]=='unlock':
            result=unlock(parts[1],user,body)
        elif parts[0]=='report':
            result=report(parts[1],user)
        elif parts[0]=='tasks':
            if parts[2]=='submit':
                body['predictions']=[Answer(item) for item in body['predictions']]
            result=operate(parts[1],parts[2],SimpleNamespace(**body),user)
        elif parts[0]=='awards':
            result=awards(parts[1])
        elif parts[0]=='check':
            result=compare(body)
        elif parts[0]=='evidence-test':
            result=run_cases()
        else:
            raise HTTPException(404,'请使用本机完整版')
        return json.dumps(result)
    except HTTPException as error:
        return json.dumps(dict(detail=error.args[1]))
