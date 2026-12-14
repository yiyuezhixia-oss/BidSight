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
NEWS_SNAPSHOT = {"730890": {"mode": "live", "provider": "Google News", "query": "US steel imports", "items": [{"title": "The U.S. steel trade deficit totaled 200 million metric tons over 10 years - Opportimes", "link": "https://news.google.com/rss/articles/CBMipwFBVV95cUxOV1ZCV0VjWmFzOVEzcHFJcEZLN3lycFgxMGp5Q0xVcWV3Ukw3bk9oeW5rRXR1eUN5UkRhV1FUcDFUcTd4cllHYmFxbmR1QzBJNElRU1BJUkJwR2NGUF91NUh4ZkFjNTRaWWU5MS10ZVdoQ21WelRoQktpZzN5YUwtMlFSVEFEUUVKWHJmTTRxSUYxT3lyYk4zVWMyTzlZcWM1LWNiaEtVNA?oc=5", "source": "Opportimes", "date": "Sat, 12 Dec 2026 03:23:07 GMT"}, {"title": "Steel Imports Up 3.4% In August vs. July - American Iron and Steel Institute", "link": "https://news.google.com/rss/articles/CBMieEFVX3lxTE16LVUtVkJLRVpEYWlkLVZMeUI4ZW5VNEJocm9tMk5sVlF4WGwtRi0yUnpsV0RpMDduQnd5UDI4RHhsMElWdy14MGc3TGpsek1qRGhzY2E1dlFxdXFMQktVR0pmNC1LZ1E5a2pNR2xTbk9uOHZhMTNpRw?oc=5", "source": "American Iron and Steel Institute", "date": "Thu, 24 Sep 2026 07:00:00 GMT"}, {"title": "US announces preliminary countervailing duty rates on hot-rolled flat steel imports from South Korea - SteelRadar", "link": "https://news.google.com/rss/articles/CBMiywFBVV95cUxQcUpUbXhIWjFvdkxMbVl0MW9kekI1WXViWjZfX3lNOF8wM1FKdk5YdEFTRUNvZGtIeDN4VnZudjZVX0JiVjVpZ2U4SG5vc2JKbFl1MUcxYTBmaUJjUk5BTHhrc1NQejA4Z1hlVWNORkVrSENPRzNYdlpRWWVTOVlWcTZ6MkNTcVdGV0NUVHlpeUlHTUU5WThueUVFUTFNRW1fNTJhZFhXbjdjbEttMkZnR08yOUx1X1BsVHplTWFZaHpXUGxremFZRlA4aw?oc=5", "source": "SteelRadar", "date": "Sun, 13 Dec 2026 10:38:26 GMT"}, {"title": "The US reduced its steel imports by 11% m/m in October - GMK Center", "link": "https://news.google.com/rss/articles/CBMiiAFBVV95cUxPVFdNWlpfTlhia1JKdmJPRkhvT011a2MxbHB4c0VCNUd1LTBpWHR5WS1pYTlLQ0FTUGdHamI4MlZxNkE5WWItVkI0cE9vQm5rdGV1ZnB6bnVMeVVCQ0hXNXBXOVA2cFRqNHhEc2VkZzhSeWFfOXdtX1p3YmgwNnFXUGpVODBDS2sw0gGOAUFVX3lxTFBpWHdCV1I1UzF3SnRmN0NldDBhNGVPYzNXVWVobEVzUjBuZ1ZlUnAzQlVJUTUxUjExazZYLUNsdldfQ2dWckhkQ1VyMXhqb0N5V2hObzJpX0lkcjlIZWt2LWZ1OUF0LTd0Z3RENi1heWpCdThHeS1aRUNCT3l1RnBhMVUxMVFlSDhvVnp3eFE?oc=5", "source": "GMK Center", "date": "Thu, 26 Nov 2026 13:22:17 GMT"}, {"title": "3 Steel Stocks for 2027 as Tariffs and U.S. Demand Shape the Outlook - Nasdaq", "link": "https://news.google.com/rss/articles/CBMikAFBVV95cUxQNTF4V3BfYTVlcFlXem1vaEYtUnUyNU1Dd1Z2dEJ2V19aY3A4el9tQU5yRWROdUdPM1BXQ0pyVndWOUFSX21xRU04NUFOMEN1d1lYbDBuWnFPS05HYjlGZGRjWm9BN2ZaNkdockhfeF81UFpRXzFLWXRlZHg2QjBGamdJVjVFZDJxTXNhcFpibF8?oc=5", "source": "Nasdaq", "date": "Fri, 11 Dec 2026 13:14:00 GMT"}, {"title": "US steel imports fall but flat-rolled volumes remain elevated - Steel Market Update", "link": "https://news.google.com/rss/articles/CBMiqwFBVV95cUxQUVZEZVVwNUhUcEZlZE94NU5lRzdUTG80aVBZYlJZc3BVTU1TX3M5Tmlvc1RlLWRkUG9iZmM5V18zZzlRQzFrNHBQZnhRYTd4ajFFT3Q2NzNPeVQzQXNTTHd6bVRDRnJCalgteHlZaFczMjZ2eVE3OXE0Y0JkbVZjbWlUaVNQSGw3Ylhpa1d1SERsdFExZjEtN2U5YldlRktXR3Y4aEw1LU9IaDA?oc=5", "source": "Steel Market Update", "date": "Mon, 07 Dec 2026 22:12:02 GMT"}], "at": "2026-12-14T07:31:06.280117+00:00"}, "853710": {"mode": "live", "provider": "Google News", "query": "US electrical equipment imports", "items": [{"title": "Executive Order Restricts U.S. Imports of Certain Bulk-Power System Equipment - Orrick", "link": "https://news.google.com/rss/articles/CBMiugFBVV95cUxOUTUyMVNhaFAtaml3SFZ6Mmx6VjI4bkJobG1Jbkp4T3ZLUGJtUlVrTWJuVlZfQ3Bxb0dzcDh6b3ozdHllQWpaVUFxdTl6cW9aZEw4RVFyZ1NkdGxKaW1VeHBsREtpdGFVd0puQ2syS3ZVb0llU1lrMXZxM0JKUXR3MkI0bWpHc1ZkX3I0ZFFxS0IzcGxmXzhoUWZscG9FRkI3NU0zZUx3SDdJeVdEVDQ1Zkp6dGJmamtGbFE?oc=5", "source": "Orrick", "date": "Tue, 01 Sep 2026 07:00:00 GMT"}, {"title": "Electric System Equipment Imports from Some Countries Prohibited - Sandler, Travis & Rosenberg, P.A.", "link": "https://news.google.com/rss/articles/CBMizwFBVV95cUxQQkFzcWFzbnhIb2NCT3RtUXg2c2puRGpLSDN5dVVjRHFBY0pXU2ZMOUFQX3lqRUVNNkFNa19wTFVvNy1Hc1dWbFUwN2NMTm5Vd1RmdkU1SlNKZGR6d1A3OTJsNWxwazF4SEZZSmdseTJNQVpuRXMzRkFTQkwyMU1FZWJ0RVF3WklOcFV4aXhVWmF5MXV3RzZnUGhJZEd2T2d5VGdfUWh3VEVxRFV2bC0tUUV4WUQyNGJkMTdQWVNXcGNBMF8yTTc1ZU8wMDRxYVU?oc=5", "source": "Sandler, Travis & Rosenberg, P.A.", "date": "Fri, 28 Aug 2026 07:00:00 GMT"}, {"title": "Europe is selling more into the US AI build-out, but losing market share - ING Think", "link": "https://news.google.com/rss/articles/CBMipwFBVV95cUxQcTNMcnIxZGllTnI3OTh2NWdtUVZWbmRLenF0b2xoeW0wUVNVQUhXUDZ2aTI3R3B1elcwdVJRTEU0ejFrUG9XVnBKajU0NmZKcW1zUGpJZTU0ZllUQVZRM0tMenNjV0kwbkJlVGZEQXhHVW9CazM1SE80eTJCdGx1MUVkLTRnMlV1Ujc1T01vZ3lTaHFqVVJsX0UzZkhBbXhIS0NCcU04QQ?oc=5", "source": "ING Think", "date": "Tue, 10 Nov 2026 08:00:00 GMT"}, {"title": "Battery storage set to be the most affected segment under the US order on Chinese electrical equipment - Review Energy", "link": "https://news.google.com/rss/articles/CBMi4AFBVV95cUxOWGZnRk5HRkJMTU5RaXBPakNtMlBJYmt2eExpeTVMN1g1VGpjX0VJRWJVNVc4TTlXazFjejltbm1DdFdJQ0VTVHo3OVNvc2IycmZqdkFaT0NVSGtGRWhMamh6ZWI5QnRCMnZJd2ctU2p4bmdpUVREdWFMWkNRWlU1cjZZeVNTQ09DVENvRDZkSDZSbmEwUDVmY0dFdU9KcnZINFViWDEyOUp1RWN4aTBTcUNqVk5GSmVoSnR6bGh4eWpoajBLR3N2V0JYTnYzUnpNMGtIb2VqSnhUT0xGN2lCbw?oc=5", "source": "Review Energy", "date": "Tue, 13 Oct 2026 22:16:05 GMT"}, {"title": "Trump Restricts Import of Bulk Power System Equipment - RTO Insider", "link": "https://news.google.com/rss/articles/CBMikgFBVV95cUxNOEJtcTdHTXFQNG9IX2FCUHRtN0Qyd052Q3FRdEMzdTk5TFN2OGZWNnN3eTJGSldZdllOUHVIRlNqdnYxaWdVRW9PS1pteUFvZE4wUFpvYlExVEZiUk1tdEdwOTZwUFE1TEVXQWZYajM3ajhhTTBuQUk4ZG5uMXVrNzJxTndaSmQzWGdBQlRoSFR1UQ?oc=5", "source": "RTO Insider", "date": "Thu, 27 Aug 2026 07:00:00 GMT"}, {"title": "Imports mute AI's boost to GDP - Axios", "link": "https://news.google.com/rss/articles/CBMiYkFVX3lxTFBLTW5nWnlORmVROVY0SnRfUFRGXzJZcVhyOERfQURwNzlTYUQwSF9wWk1LNU5MT3pVOWVCLXlkSENJTVAyamdyN0psVGZUdE1KWXlYY05CSkY4eU9HMHRJTVh3?oc=5", "source": "Axios", "date": "Tue, 28 Jul 2026 07:00:00 GMT"}], "at": "2026-12-14T07:30:45.615141+00:00"}, "842810": {"mode": "live", "provider": "Google News", "query": "US elevator imports", "items": [{"title": "US goods trade deficit deteriorates further as AI helps to lift imports to record high - Reuters", "link": "https://news.google.com/rss/articles/CBMilAFBVV95cUxPOUhkOFctdmNWVmE4V25NYVFPXy1fbmpLZnJubGRnZDZQVkk1alZaNE1hMjNJMkVxMFY5aFZVclJnTmM5WkhEVjM0OUFlMEVXc2pLX3VGMzBZOVFuZ0JqWHFTWWROTmY5dkFzMDdSTFR4THE2WEt6dmd6ZVVob1kwOFdyUHpvaVZndmExTTEtbG80VVN4?oc=5", "source": "Reuters", "date": "Fri, 27 Nov 2026 08:00:00 GMT"}, {"title": "U.S. lifts ban on cattle imports from Mexico - upi", "link": "https://news.google.com/rss/articles/CBMifEFVX3lxTFBJQlZoVkMxS2lkTWRtcWc5UGVpeUlJVldmbUVkRW1wZUtQZUhfYkd6SjlMNnJ3NHI2WHRCQ3FYRF9QYUtDYXR1cC15TVVMNW9NaUgxdUpLenA0Tl9NT1ROMjJNamdqMDI3M2pQMHhWY0I0SFl1bkpBZTl2WFjSAYIBQVVfeXFMUHVfM0lxdzIzR0R0eGNqc0VKS01ranI0MEdXTnlBNXdzZkQySFhUb1c4VFhzN3pDanBTUktHeTFsQVg4UW13bFZETzBUSnpwemVUVlhhbFI2QTJNRDVHMVFHRzBCeVluekJMaFlLbVdxOWtkQ2VHanFaTUMxVi1nOTY3Zw?oc=5", "source": "upi", "date": "Sat, 25 Jul 2026 07:00:00 GMT"}, {"title": "Trump faces backlash from Republicans over plan to lift tariffs on beef imports - The Guardian", "link": "https://news.google.com/rss/articles/CBMilwFBVV95cUxObllXeVE3REdnS3BPN3QtcUlwcnhfMV9iT1VsajhwX3hYOFhJNXRrdWFYT1ZvTmRUNks0VkpiNWJMRnRmbnkzT1dYTzZkYktTYjNNTzJNRTRrMUNlQWlTWl9xc2g1THpqYm9KWUJ1TVdLUDE0ZHhVQlh3WmRpNW1jLUlNOVl3TjRpeGZVTWR3OEMzZU81S3o0?oc=5", "source": "The Guardian", "date": "Tue, 25 Aug 2026 07:00:00 GMT"}, {"title": "Colombia lifts ban on U.S. pork offal, swine genetics imports - National Hog Farmer", "link": "https://news.google.com/rss/articles/CBMiqAFBVV95cUxOSHpCaF8yOEIxS2w2VXhYcERmTGlvYlVWc3VEaWN6c3h6eXQ4cjVRUGVFWEQxR2pyREM2eEhoRjZEV0ZYLTFIOHdPS0RtcVhMWjNtS2I4enc1SjhWZVc3RWJVN0NidzNFQ3RkODJRVmpvd2p4R2lnMmxudk5uZDcxbmM3NHZBZ1JtY2IzY1F6bTFrM1hfRGszNkdGQ0d4ZlVxU1QweVJscVo?oc=5", "source": "National Hog Farmer", "date": "Fri, 17 Jul 2026 07:00:00 GMT"}, {"title": "Trump temporarily lifts tariffs on ground beef imports - Anadolu Ajansı", "link": "https://news.google.com/rss/articles/CBMinAFBVV95cUxPWDhRdU1WSWhQNmQySXZDMkE3MGNDYVd0VGFUMFRXWmF2cVV1alY2T3JrQ3V2aGRJOHhRVktzb1RBb3BITWRDVHNPNEhLbk5aT0hySUtiMGg5TGJwZG9FQldtQjZSQ2xSVG1lQy1oR3R1cE1KRUE5dVo2YkpQY3N6VXhTQW9fanNIUmNsRk84aTVyeTE0SjZpMkVEVDg?oc=5", "source": "Anadolu Ajansı", "date": "Sat, 22 Aug 2026 07:00:00 GMT"}, {"title": "US lifts its 1997 ban on importing Ukrainian weapons — Russia remains only country on list - Euromaidan Press", "link": "https://news.google.com/rss/articles/CBMixwFBVV95cUxNdngtQktHZ2Q2ekRTSG8wb0lVVFByd3FmLVFfS3Z2am5Ca3dNeFNZQ0dxOG9HU05MRE5BX1lFVlZ2MmoyS1Q0YlpIOUt3d2RhZktjZGpiVWZ2TGtJci1CQmpFcldZZ0libTBvNERlX21vdlQ0eFZWX3FYMy13OFBESUhNSW1ydUpSSm9NYXhaZTV5R1kwSm5fc21ad0FFY0hzQm5Zc3ZzaDNud1Y5MEN2UllGajdfMkdFYlkzUzRaVWwxTDZqUF9R?oc=5", "source": "Euromaidan Press", "date": "Thu, 07 May 2026 07:00:00 GMT"}], "at": "2026-12-14T07:25:21.551805+00:00"}, "848180": {"mode": "live", "provider": "Google News", "query": "US industrial valve imports", "items": [{"title": "Air Release Valves Market To 2035: Data Center Cooling Demand Supports 5–7% CAGR - News and Statistics - IndexBox", "link": "https://news.google.com/rss/articles/CBMitgFBVV95cUxQdHhVRUtjWnBqSkpYOUhhT3lWa2RockVCXzJFRjFrN0F4dzMwVDRPNVRiYkF5YThOck43b0Z1SGRHeVNYWTNZRUQxTFVyM2tqbXM4aHdlY3NKT3phMm5MVXhHdGVGT19IS01pXzhFMThQNzNoWHpjTExXNk1reW1LMEpJOFc1Y0RBRTNEU3BPaDRaOXFEM2k5RmRYbXdNRVg4RFExQjBNUW9jd0tVbmNwYkZHM2sydw?oc=5", "source": "IndexBox", "date": "Sat, 12 Dec 2026 12:31:06 GMT"}, {"title": "House passes bill to ban US imports of Chinese autos - The Standard (HK)", "link": "https://news.google.com/rss/articles/CBMipwFBVV95cUxNTVoyZ2lsVVowNjI5U05yTU5waEMybm9vell0bUN0bVdkUldmT3BldzFsWHhNRGVOZ1RUOW9iMXRpenJLSTgxX1ZTVG5ZTDNmNElpR1pFb2hTeWRVcm1JVjFMOGxMSWlnbngycVVpUFpNTG9iQVNaRkpFVmhXNkdvbDlWWnZhR3djWE4zd1lWU1hncmVTdWxJQWhIeUlnM1pfZW9uQm91SQ?oc=5", "source": "The Standard (HK)", "date": "Thu, 10 Dec 2026 11:18:39 GMT"}, {"title": "Steam Frame is Poised for Launch as Units Begin Reaching the US - Road to VR", "link": "https://news.google.com/rss/articles/CBMia0FVX3lxTFBMTHVRSEN1dWdhN2licUF0VTA2SmdvdExFc3hGNng5dUFkZHFQR21NajVpWWk3a0VaVzc4dUFQV196YXlxQ2RScmxOSVM4QzBLa01OOWJHOWFfRjRxUUdtM3ZkTWtFTU80a2dv?oc=5", "source": "Road to VR", "date": "Fri, 12 Jun 2026 07:00:00 GMT"}, {"title": "The trade deficit fell in June, but remains high - Marketplace.org", "link": "https://news.google.com/rss/articles/CBMilwFBVV95cUxQOGliSzA0YWMzcUZOdDJJbldnX0hKc0ZUd2hDNTVUUUJ4MmFLWlRpTXNYWmdIWUhQWXA3a2tXUGx2amZnRVpkLXJkV0gyNkEzNjdKSjJDanhBeHNITl92TWdndll0V0RseUZza1I2VnZjOTNTZnI0QlNOQUsydDFnSjJrYTNkU1drNkFxNDhlQnl1TXdYUi1F?oc=5", "source": "Marketplace.org", "date": "Tue, 28 Jul 2026 07:00:00 GMT"}, {"title": "Steam Machine Incoming? Valve Imports Thousands of 'Game Consoles' Into the US - PCMag", "link": "https://news.google.com/rss/articles/CBMioAFBVV95cUxPeDNNN1JFT2Y3MXZBQ2phRkh0OF9kUENRVTlYbTdna3JUeTVEcmNCdnpoWURsRmRWRUstdzJxR0JMWGszR1ZUM214dXZ3Tk9aT05nVklQa2JtUy1tWlFOTHlkdFhidmh1cEVhN3J5T3BzVmZLbElfeFdrRng4aWNmbXJyRkYzSmJqeHQwbEdLZWh2MGI4d2FEMncxMmQ4eWxo?oc=5", "source": "PCMag", "date": "Tue, 05 May 2026 07:00:00 GMT"}, {"title": "The US-EU Trade Agreement Goes Live July 1: What Importers Need to Know - Flexport", "link": "https://news.google.com/rss/articles/CBMiqAFBVV95cUxPM3V5Q0lUcnRqUjdHNEdOTXV3bGpWaU5EZ1hIdW5zSGtLU1NhY1JQN1E0UXNoY1Jpa3pVX2t6MHNYMktsTkhHYjV1N2tJX1FGZUlybkd2ZzByaFptQkJiZTdCZkh3WmtMTEhVaHBWZXZoNEo3eFFpZzA2ejlyck1FS2dtQi1QTVJLQnF1Zm1vbGdwb2NJaEJ5WWpDTmtrUnVkZmpkSUxNQ20?oc=5", "source": "Flexport", "date": "Tue, 30 Jun 2026 07:00:00 GMT"}], "at": "2026-12-14T07:30:57.188976+00:00"}, "841583": {"mode": "live", "provider": "Google News", "query": "US HVAC equipment imports", "items": [{"title": "New Tariffs Could Increase HVAC Equipment and Components Costs - ACHR News", "link": "https://news.google.com/rss/articles/CBMipgFBVV95cUxOVVhPSXRJZEpFZi1mYkZ4bldOLXJrbWNKbmczWjAzR1I1ekNSS2VXYkhKREVtODJzZ29UeWctRU50QllWMlA3YmpESUUwTzdHUi1CQWgtMHhGdFNVN2dBczYxRnhscmxlbUFxM21fb1ZBenNhZm5PTzNGMVVLbGIzVk50MUFhYU1XQTYzYWNTVVJneDNmdWo5TU1zV3hlTWc5Y21RUXBR?oc=5", "source": "ACHR News", "date": "Wed, 29 Jul 2026 07:00:00 GMT"}, {"title": "Europe is selling more into the US AI build-out, but losing market share - ING Think", "link": "https://news.google.com/rss/articles/CBMipwFBVV95cUxQcTNMcnIxZGllTnI3OTh2NWdtUVZWbmRLenF0b2xoeW0wUVNVQUhXUDZ2aTI3R3B1elcwdVJRTEU0ejFrUG9XVnBKajU0NmZKcW1zUGpJZTU0ZllUQVZRM0tMenNjV0kwbkJlVGZEQXhHVW9CazM1SE80eTJCdGx1MUVkLTRnMlV1Ujc1T01vZ3lTaHFqVVJsX0UzZkhBbXhIS0NCcU04QQ?oc=5", "source": "ING Think", "date": "Tue, 10 Nov 2026 08:00:00 GMT"}, {"title": "Trump Amends Tariffs On Steel, Aluminum, And Copper Imports - Legal 500", "link": "https://news.google.com/rss/articles/CBMixgFBVV95cUxQc2YtS3BmXzlsRlBwaERhWUVVQkpQTmlPUGRMUDQwMmdGRjZSbE9kN2RSRjlwWkZqVkxjZUtHWVhkMElxM1BMRFF6YzFkdHNzNWFPMEhaWXZ0aExMQ21wTHFJS0VLbW5wVUdraEd4THVuQTAyaHNzVERqSHFVcldMRUFEWnNhVkV4ZXotOTA5NFRzVjJoY19ZWXFtWnFXbzBVSnFzaFJ3dEEzNWU5RldPdnlMSWc0bXFPT3pqRFpFRUoyN3A1N1E?oc=5", "source": "Legal 500", "date": "Mon, 02 Nov 2026 08:26:40 GMT"}, {"title": "After court nixed Trump's import surcharge, US tariffs on 60 countries could raise HVAC costs - The Cool Down", "link": "https://news.google.com/rss/articles/CBMigAFBVV95cUxOWV9sakprbFotTTM1VF85UWxLUDNfemJzdUNYd1g1ZkpXRkEtaDEtMDNETkxkeFNQSG5VN0s3TFlHYmFWYnV6aXFSSWFxZlZ6MXNSQ1Z5NC1Bc19CdmlQekZNb2pXZy1FY2xOOHhWTTd4U0NPemFZaUtabm1DbzdZWQ?oc=5", "source": "The Cool Down", "date": "Mon, 03 Aug 2026 07:00:00 GMT"}, {"title": "U.S.-Canada Tariffs: Timeline of Key Dates and Documents - Lexology", "link": "https://news.google.com/rss/articles/CBMiiwFBVV95cUxNQkNfYUxuVGFWNGtlTk1DU3JYd3E2MW5rZGdLTnFGNzV4RWFuLV9JckdkQy1uWW9kUE1ZMEFXQjl5ZnRiZS1HV2VzRS1SRVFKTmlMS0ZBeExKdDNsbHU1TU1oT3FIRXhjX2VISWJSSWlubm9mWkZaaHlqX0RBeERBWXRBNWYxS0c4SHMw?oc=5", "source": "Lexology", "date": "Fri, 07 Aug 2026 07:00:00 GMT"}, {"title": "As the (Customs and Trade) World Turns: June 2026 - ArentFox Schiff", "link": "https://news.google.com/rss/articles/CBMirwFBVV95cUxQVEdCamdfNFduaHFZZUI1NFZtUEV4UmFud1FnR1RSVnQxU0dXeEU4dkNjYjNaSmZaY2tDbzNleHhkVTBNamNQRE5Fb3kyTDVnVDlPYjJHbi1WOTMtdVpSNWNnOHc1UU1ZRlZaVWhwaE1VQ0hZdjhoUERpNjJPUHNjOS10RWU0WlAxQTJVZ1kzRXZzQlF4VkJvSWNIZWlfTk9MTXNBa0Q4dk83U1hiNXJF?oc=5", "source": "ArentFox Schiff", "date": "Thu, 25 Jun 2026 07:00:00 GMT"}], "at": "2026-12-14T07:25:11.411876+00:00"}, "850131": {"mode": "live", "provider": "Google News", "query": "US industrial motor imports", "items": [{"title": "America Needs an Industrial Strategy for Motor Vehicles | Reports & Briefings | May 11, 2026 - Information Technology and Innovation Foundation", "link": "https://news.google.com/rss/articles/CBMingFBVV95cUxPNC1GejJTbFk1NC1jYmlkQTVuVG1EZHlsd0RpZlNSekxjZ2gtQmJUc1dFUFVXVWlJanYwczV4ODlpWUxFVlNZTktDdjhGcWhSRzlOZXFLSHJmOEdscTByck8yaEhvUWY2Z0s3dUN6VmRzVkdKT2JPUkJhdmpHY0dJLW1aRWlodHQ0dnNwa3NOUExNakU5R0p3ZGliZThWUQ?oc=5", "source": "Information Technology and Innovation Foundation", "date": "Mon, 11 May 2026 07:00:00 GMT"}, {"title": "US Tariffs on Canada’s auto industry expose US jobs and GDP - Oxford Economics", "link": "https://news.google.com/rss/articles/CBMiogFBVV95cUxPMFdUMHQxUkRxbTJ2dmYwYTNGQlZzZTc0ZGNjWXlVQXlrcFJEbmlrTDlMblJmRW80dDRzcm1aVTdyaFdHV0VkaTZWbVI5MnpJeWdxa2FnZ2hkMXdLUjdtdjVDV25pWlZ3YnI4TE56Z05YZTZQc05QY0t3WTdlMjgzeW1zdzgxZWE4cHVZanRGTHRWUUIxYkF1eDNuQm9NdHNqZ2c?oc=5", "source": "Oxford Economics", "date": "Fri, 25 Sep 2026 07:00:00 GMT"}, {"title": "Higher tariffs on Canadian imports would be 'catastrophic,' Honda exec says - Reuters", "link": "https://news.google.com/rss/articles/CBMi0AFBVV95cUxOTldtRFI4Ni1TRHVGb3dzY1BvblpOVG0zMUNrSndrLUJBSHdnZWQtekdoSmM3cjRPN3N5UHRtQ0E2a0Z0M3NzOFRFTjliZW1XR3VoQjNIYTRMMktsaHZZVGFZdW41RUp2TnVhRFNzYS1RZmEzRERBVWhrTkRfQTF5YmxXTGRITVRfZlp3ZmtvLW5QblgyM3l1ZXhCVGd0Y1ROb0doaDN2WWI0Q25jNUlRS2xST2NlY1doVTRIdnZqUzg4UHpJZ21lS1BkdU5Xa2Q1?oc=5", "source": "Reuters", "date": "Tue, 27 Oct 2026 07:00:00 GMT"}, {"title": "Canadian auto imports from Japan, China jump, as tariffs erode U.S.-made vehicle sales - Automotive News", "link": "https://news.google.com/rss/articles/CBMipAFBVV95cUxObnEtdTFWaEtzVnB0VE1jTnhmdWpTU3huSVFUaVBPZE82a3dxZWNpYUozbTFrcUNyeGlxelE2QUh1RVBnU0N6bnFud2xlWTkwVlNhWldweFFzX3dJSDlVa1lXVVIxaHQ3STVWWnRadGpwM0VfR1pRMHpRdjZmdkJxUFQyVlctR3VYRi1IczhmM2JwZ0FHTG1uTmRqOGtxY04tb1J4bg?oc=5", "source": "Automotive News", "date": "Wed, 30 Sep 2026 07:00:00 GMT"}, {"title": "China denounces US bill banning auto imports - 香港電台新聞網", "link": "https://news.google.com/rss/articles/CBMib0FVX3lxTE1QU2FfRzNzbzlLXy1mem8yZW1fX2xfdkZCMF9Ud2VNZGg2cWNqZllaVmNJb211SjQ4UjdSblp6MDJNV2J3enpuRVA0d3BqaTdYWkdCNlN0LVhLbFdZcjBneXZ4N2JHOGx1clZjaktqWQ?oc=5", "source": "香港電台新聞網", "date": "Thu, 10 Dec 2026 09:36:00 GMT"}, {"title": "US Weighs Tougher Auto Import Rules to Accelerate Reshoring - Bloomberg", "link": "https://news.google.com/rss/articles/CBMirwFBVV95cUxQRDFTSTFYRGJ4QWZWWndSYkpJTVF1U0tidUZoWFV5N3J0V3kyUGFQcUwwLWduNGJUSmREOExmV3lWQXI5WlBNYmMyMzVTTEVXbmJheGZwSDNMQUhkUGJsRzFpbUdoTWl1V1FORHB5WEpGSC1IRm9BUC1PRk1PUE53M0hpTUNIMWVZMXY3R1pnb0Vpem5MdnlNRmtUdlppbXZTZ2s3VHVYX3d3S3B6YUsw?oc=5", "source": "Bloomberg", "date": "Fri, 17 Apr 2026 07:00:00 GMT"}], "at": "2026-12-14T07:31:42.519337+00:00"}, "841850": {"mode": "live", "provider": "Google News", "query": "US refrigeration equipment imports", "items": [{"title": "Europe’s Vulnerabilities Are Home-Made, Not Imported - Social Europe", "link": "https://news.google.com/rss/articles/CBMihAFBVV95cUxNY3VJWkt6TDM2b1ZIX1VKWE53OTRLSFZFTVJsSTZNby1ydXNFei1ZSXZrM2xGUGlaNGNtMUpYdmVFUExiR2pIMk5vVENDS3p0OE8tbThRQWxPV3FRUUVtY2xZdkZqZ2VEcjBLNXBRR2RzWVRKUWQ4WHZnRVB1OXhiTURoT0o?oc=5", "source": "Social Europe", "date": "Tue, 24 Nov 2026 08:00:00 GMT"}, {"title": "OMAN: Refrigerant and Equipment Import Rules Updated - HKTDC Research", "link": "https://news.google.com/rss/articles/CBMiYkFVX3lxTE56TlYwbXhRV0dLUU5LQWtoZVNOdXd4cGh4bXoyWDNzU19zY3lxbmh1QkhnTTF1QnkyTDZKOGktTk0xblFMY3FBaWlvTTNobFppRlBJMVBabkY4Nm9Nam5QcTl3?oc=5", "source": "HKTDC Research", "date": "Mon, 16 Nov 2026 08:00:00 GMT"}, {"title": "EPA Delays Low-GWP Refrigerant Deadlines, Splitting the US Cooling Industry - Refindustry", "link": "https://news.google.com/rss/articles/CBMirAFBVV95cUxNaTZpeWZhQWM3WTJSck8wRmlYSjhqVWxabXVsb0tOemhzOTF6Y0plamowdXhkbGZreHNRUGJvald1azl2MWU2NEJveXhpWTk4ZEJ6NkpRVGNFUnBRS29ZcGF2aEFsSVd2NmhORWM5Qk9zUW0wN3lFa2FIeXNBX2U0T19kX1hNTWdHTmczUEl5aDdreExLNFlTWmRTQnNVOE83T1BnRTNUS29uUF9M?oc=5", "source": "Refindustry", "date": "Mon, 25 May 2026 07:00:00 GMT"}, {"title": "US EPA condemned for \"reckless\" act - Cooling Post", "link": "https://news.google.com/rss/articles/CBMifkFVX3lxTE40ZUY1YzRXMVRZVlhCRGwwR3Z6TVpkS1I0Q3VfWVhjYndlTXhDWURuT3VOd3BPcGRXUktDUTF5NGNuQUFKdHB0Q1dwT0hzQk1va2k5eE1ybnU0MkRYWUFGbUNxYkF5S053My1ENTFKdzV6T1J4dHhpdWFCWmE1UQ?oc=5", "source": "Cooling Post", "date": "Thu, 21 May 2026 07:00:00 GMT"}, {"title": "US Revises 50% Tariffs on Canadian Imports - Thomasnet", "link": "https://news.google.com/rss/articles/CBMia0FVX3lxTE03Z1VjZV9LRmR3Sl9uUUxzLW1ueFVHTnNOcTNtXzZXYzExRFZkYmcxVm5fS0pmVzlEd19LWkJEVlhhaVdyak83SmxlNjZwU25yN3hUZ0JVQ3JzOTlYMWJqMTRQckEtTE1IVWY0?oc=5", "source": "Thomasnet", "date": "Mon, 26 Oct 2026 07:00:00 GMT"}, {"title": "AHRI and Other Trade Groups Challenge U.S. EPA’s Reconsideration of Technology Transitions Rule - NaturalRefrigerants.com", "link": "https://news.google.com/rss/articles/CBMiywFBVV95cUxORE1Nd29wRS1oV24ySG1zTllJSWpXSGk1WGVId2RXLVlHeUtybXo2WDhOdmJJTVh5M1BGN0xER3NVS3FMalEwcGVUa2xUamNjRDNzZ2VuWVdmYzRPZEI0c2hzcjRNLU9scGI2NE80SkFlQ3NwalBLaDVPZ2lvckRCVXFCcFhVemlTUjRiQUNVbVNGWkpqU3N2R3oxNHFxYkRZT0pMNnk5Zk1FRWJXVHJTVmt4QzBoSFhHalJ1cmVHVnRpanRxalBHempIOA?oc=5", "source": "NaturalRefrigerants.com", "date": "Fri, 03 Jul 2026 07:00:00 GMT"}], "at": "2026-12-14T07:26:37.866341+00:00"}, "841370": {"mode": "live", "provider": "Google News", "query": "US industrial pump imports", "items": [{"title": "LNG Pumps Market in Canada: Size, Trends and Forecast to 2035 - IndexBox", "link": "https://news.google.com/rss/articles/CBMingFBVV95cUxPX3haM0l4YjhJY0FBZnF0MG9BNW5fVFRhTFNvZ2dtemtZeDVLN01VcnpLMXJiVHp3OHRXTy1GNnBYMTA4VVFIV3J0N2pqUWRtWWtzMl9rOGUtTnZvNWFhcXRCekJhbTN1cE5GWHk4dlFEczlDRGlNYmloRmxuaHJ5TmVxR3JxR0x0dnFCN1RpOVlUNUJ5Z1FMZXFlSVpIZw?oc=5", "source": "IndexBox", "date": "Sat, 12 Dec 2026 08:00:00 GMT"}, {"title": "Top 10 Gear Pumps Manufacturers and Suppliers: 2026 Comparison Guide - Thomasnet", "link": "https://news.google.com/rss/articles/CBMijAFBVV95cUxPYUFneGpWYUJuUmdPNXNHeVdoSU5Tc2NBcWotblFvSk1FVFQ5QXc2MkNXMDVMVkFhSFNvODU2dUQ2azRGUnpaYm1YZ0ZEWWp4MGprV0FTMjh5QkVTalhrZTdBUlVxOVNoOGNNS09qRUd2bGxkTnJBMHZQUlZwS0ZiMVRaV25ZUWNuMW9Veg?oc=5", "source": "Thomasnet", "date": "Mon, 16 Nov 2026 08:00:00 GMT"}, {"title": "Hydraulic Pumps Market Size, Forecasts Report 2026-2035 - Global Market Insights", "link": "https://news.google.com/rss/articles/CBMidkFVX3lxTE45M3lBaHIzV21VTnA1Z2YxcW9YamNoTEZRZ2IyZ2hqZXduaXluUDZlRkx1UFhnb1JRdGhvVTZ4UXU0cVpqWllFYVY5cWsxVGFhQ3dlWXJIODc2MWloeUhCVHRYYS16b1hzaXdleDNmQWlwand5TFE?oc=5", "source": "Global Market Insights", "date": "Wed, 25 Nov 2026 19:17:51 GMT"}, {"title": "Interview: Reshoring pump production to regain control - World Pumps", "link": "https://news.google.com/rss/articles/CBMingFBVV95cUxOY2p2TS1VRnFfWFRVWHYtYWlUYmIzMlcwOGU2Z3Q0akF4M0JNd3ZoaC1ibzhLRjRFVmJpZ3JRd3h3ZEt2bUUxYXQ2dXM4ZjE3OFZFRmVILWZFWmpsd3piU2JMNzNoR293YWZUdVA1VF9IMDg3RGl1cXJwR2E1RHFVQ3pyeDQxR3R2MjlPTXY0TG9vZVJjY3hlNWJCOHZLUQ?oc=5", "source": "World Pumps", "date": "Tue, 13 Oct 2026 07:00:00 GMT"}, {"title": "U.S. government finalizes trade duties on solar imports from India, Indonesia, and Laos - pv magazine Global", "link": "https://news.google.com/rss/articles/CBMizAFBVV95cUxQaDd4UzJVcVRLRU5oZ2VzMFJQZFJsNGg0NVl0MDlOekNfT3dTSF9rZzNFOWx6QjZ5M3VkenFCa21ibzFfajdhbjBRbHpnQTBma2k1UzlvM1FPMG1Fc2ttLWpfX2FOc04waHVtUmFLTTNSaUNPN2JBbUZPR1VNOVJwTnlJQnFFQlE0MEl2MTdZcldEbVNUTlFHS2U2ZUFzWkFYSHNpRHJScHN2dy1jcmxUWkNtRE9yaVFEZGxFeXFMLTgzN2s3bkRIWTlsZlU?oc=5", "source": "pv magazine Global", "date": "Mon, 14 Sep 2026 07:00:00 GMT"}, {"title": "Trump admin bans ‘new’ foreign-made inverters. What does that mean? - Canary Media", "link": "https://news.google.com/rss/articles/CBMingFBVV95cUxPSkdiTEJXaWhFZ0FZSEd3b0pycHhNRkM1emdha0NZbjlRQmViWDFpSklQNTBkN1NBRGk5cUgydTdPM2psVmtoY2F2UUZ5ZDBMNXJpbmdWdDFnVlp0TkluOTdQRk1RbGVJRGdZcHY4eDNicGVCVDlrcG1SeTFvWUJoRVhKdkJpSU1rRmxZUkxKQnA1eHdvdTBNTGhrY0ZrZw?oc=5", "source": "Canary Media", "date": "Wed, 29 Jul 2026 07:00:00 GMT"}], "at": "2026-12-14T07:31:18.526729+00:00"}, "850422": {"mode": "live", "provider": "Google News", "query": "US power transformer imports", "items": [{"title": "A Transformer Shortage Threatens the Age of Electricity - Carnegie Endowment for International Peace", "link": "https://news.google.com/rss/articles/CBMipAFBVV95cUxPMTRja01vXy1sQVUtUWxGczB6RS1wdTZLeWJ4N3JoX3ZyNUR1Zy1vY0hVRWNGQkYtTkYwMk1fWDV4SGcyZHZ6YkV2T3JvSW13MUZEUWNvSjVOS1NCUjRBcUZjWGQ4WTRaLUQ0dlpPX2RSQlVuX0pONXljZFJMcUJyQ2cybExxaEV2eG9yUFRYVEVXeDNqWG5aTGpwNURsN2lwQjFCUw?oc=5", "source": "Carnegie Endowment for International Peace", "date": "Tue, 08 Dec 2026 18:32:59 GMT"}, {"title": "US power transformer buyers scramble for imports, factory slots - Reuters", "link": "https://news.google.com/rss/articles/CBMiuAFBVV95cUxQSmRQTFc5NzNfTWxxN1BMck9qdXQ1UC1jNkh4NEVhNl9jVjkwV1AtZ3RUdHF3Z1dMLVptVGFha2RvVDg1ZnZZRVBBcW1wZE9qOV84SDRBeU5CLWR1SkNZZkJfNlppVUlkeV91RmhVdXpPdGNXSVhQY0wwSFdRT3NrZUNjc2swcXlvVHBtckRVaWJyTGRlZnQ2YXNyQ24tMkltaGo5MXZDM0Y2b01oU01TbmV6MW1oa0E2?oc=5", "source": "Reuters", "date": "Mon, 11 May 2026 07:00:00 GMT"}, {"title": "Electrical Transformers (HS: 8504) Product Trade, Exporters and Importers | The Observatory of Economic Complexity - The Observatory of Economic Complexity", "link": "https://news.google.com/rss/articles/CBMiZkFVX3lxTFBUVFJZY0JVdEtPV1lpOUVEbzRqYlNFNFNLcGZEZ1VhX2RHclRGVHo1SzdjSTBlWWVna2RrNXRGVGxSVE43NTRCVEpKcTk3b3hXaVEzSkNCNXdlc3lVYXBEcUFyUHRSdw?oc=5", "source": "The Observatory of Economic Complexity", "date": "Wed, 02 Dec 2026 08:00:00 GMT"}, {"title": "US executive order banning Chinese bulk-power equipment set to worsen critical transformer shortage - Wood Mackenzie", "link": "https://news.google.com/rss/articles/CBMi1gFBVV95cUxQd3c4NFJFT2hld2ExSlEtOTFYM0xHUXhWbmdsbldWNlFBVGU3Ml9zVlJKYllIRlZwZmlpMzJoeDd0Vm5ISWswTmFZOWdad0FIS25DUjBtdGZOdTJjeGFWY05SMW1lZzdmRGpCaWZndDFuZEdkVlVSbUduX2lseWpUbFFaTEMtcl91M0NraDAyOXE0VmZpMWJERnBnWXlpSjBfSHJTUkI0eHJnQ0N2Z1BpUjA2NEpDRjFMX3NTbXBPaDllQ19LLVVhUzljd2xwX085YzJ4bDln?oc=5", "source": "Wood Mackenzie", "date": "Mon, 31 Aug 2026 07:00:00 GMT"}, {"title": "US executive order targets Chinese grid hardware, but battery storage serving AI data centers is more exposed - Rystad Energy", "link": "https://news.google.com/rss/articles/CBMitgFBVV95cUxPSVdBSlFpWUdCWkxIemR5eVFReUtwRkdQYVUtWG9NZ2dJNEU4aTBhMEY1MURvLUt6eXM1Y1E4X2owZzVEd0xXdUFxTFZ4NzdHQ1g3UEwwdFJCY25Ba0dLT1p3UXYwaGRDRmkwS0RqT2dWQ2dFWFlEclpwd0R4M2VyTkpUemdXcm0wU0VWak5pMzRyalJqMHR2eHZPUUJGZ0Z1UFJhWHVYLVROSEk0U3BrczJUZURVQQ?oc=5", "source": "Rystad Energy", "date": "Thu, 08 Oct 2026 07:00:00 GMT"}, {"title": "America’s AI Boom Has a Trade Policy Blind Spot - Coalition For A Prosperous America", "link": "https://news.google.com/rss/articles/CBMigwFBVV95cUxNVlVNQl9NTEhLbEtxa2NFeExMXzl4RjltSUxlVmk1UmJvYVNpdmt1NnB5ZF9UUkhUeVkxMnRXeTNiM3VLQnB5RkpmYi1xdDhjdlU1MFRBZlFDRTNJNzRLZG9GSklmeWxsdjNyZUJKcTlNM1RoWFZWdW5TRUpBR1ZPb09oZw?oc=5", "source": "Coalition For A Prosperous America", "date": "Tue, 05 May 2026 07:00:00 GMT"}], "at": "2026-12-14T07:31:27.208830+00:00"}, "730840": {"mode": "live", "provider": "Google News", "query": "US roofing steel imports", "items": [{"title": "U.S. Import Prices Rise 1.1% as Metal Costs Climb - Roofing Contractor", "link": "https://news.google.com/rss/articles/CBMimwFBVV95cUxQN2ZCVXBmSkJwUW8td3dBNWZFRWthNG13YnM4T0U1bTFVZy1WbDk0VHd3VHY5TENHYnhCTnNjYVE2ZVMyclUtTjI3Qm1oQy1UUlFERXRtQnBVbXB2SFFoblBMaHpjVmJsQnN4LWMwZjJVak9MMnJNYW1HS0lsbW9XN2tFQ1B6T3Z5NXIxUTkxeWphWl9QcUN1OUFaWQ?oc=5", "source": "Roofing Contractor", "date": "Tue, 17 Nov 2026 08:00:00 GMT"}, {"title": "Canada Targets Steel, Fish and Hundreds of Other Goods as Trump Trade War Escalates - U.S. News & World Report", "link": "https://news.google.com/rss/articles/CBMi1gFBVV95cUxPT181X3BidXE0QjdrQmEtTDhTN0c4XzlmNVBqaDBwM3M1QktFLVBQTi04TjhyUU1kRzNMWThCZnpUVDFaTXFsVFNMMDRpZUc5SWpDSW41d0M1SDVjVW1WNE1sVGlERF9hVHpaXzRIZURQb3FtdUtFQ3ZPbVF0ZFZ6cm51cDEwNGF3dWc4MmxsNDlfZGRlMEc4dmtieGFTcVV2anlSV1lzVWp1aHcyejlseURjOTlQT0lEbnY3Q1FKa3BzYXoxMmxZQk9zSkFYN2Y1UFRHNmNR?oc=5", "source": "U.S. News & World Report", "date": "Tue, 25 Aug 2026 07:00:00 GMT"}, {"title": "Canada targets steel, fish and hundreds of other goods as Trump trade war escalates - Agri News", "link": "https://news.google.com/rss/articles/CBMizgFBVV95cUxQWWVxZ1FxekxyOFFzc3N1NkhUSlU0bEwxMUNxOF9ybWFQVF9TVTNlYjlyUHYybklyNzBfVXdCcTBBYjhkN1hOUWJfcDIwT0E4dXMxX2c3VDVSYjlfdm5DZXpIdFZSLS1ibkRmSEtXZmZab0E3ZnR3d3NxRjd0Q3hHaTFROFFNbkhiQjdsLVhEekd5dDViTEFWR2lBYjc4YVhFZE9paE0zQlJNakJEaVpCbXdSS2lSbzY1Z01Ha2Q4SDkzVnpzbEE3X3dpQkNJZw?oc=5", "source": "Agri News", "date": "Sat, 05 Sep 2026 07:00:00 GMT"}, {"title": "Trump Tariffs Reach Some Canadian Roofing Materials - Roofing Contractor", "link": "https://news.google.com/rss/articles/CBMiowFBVV95cUxNdVdZUkFUaVBrUkRvcVBiOGlsOVNXM2ROSENKVlZuSW5hNnJ0a3ZQQlJEN0hpZWpZMkl3azlmb2xCbUVEdXlVbV9ZWWdiSVJPNnZzbWtobnRXWjduOWhoTUR1WFRYSWtYczNDbmxTMy01RWZncHJnOXI3eEswNEpGVVgySVFDS0NUT3ZpS3dsWDdUbFRIdjV4WTI2NnEwaFIxOWxV?oc=5", "source": "Roofing Contractor", "date": "Fri, 24 Jul 2026 07:00:00 GMT"}, {"title": "Canada retaliates with tariffs on $20b in US goods | World News - Jamaica Gleaner", "link": "https://news.google.com/rss/articles/CBMimAFBVV95cUxQWVpON0JIM2lXVm5rTF9xeDRqWFMwTk1ZUW9jMHl0dWFKcmczemRHM1RLOHdubThqSHFoVkc1S0FpOEtMeDVFTDhnbVV2R1lTRHNwVkhvSVdyNFZkRVNheGI5dHNfYXVZNmcwY0ZtSDRxNUk1dGVsekNHN2d4eG1tN2FxalNsZzlOQ0lSVTV2YkZRTVhCWTFFSg?oc=5", "source": "Jamaica Gleaner", "date": "Wed, 26 Aug 2026 07:00:00 GMT"}, {"title": "Canada’s new U.S. tariffs now in effect, hitting a range of construction materials and products - Ontario Construction News", "link": "https://news.google.com/rss/articles/CBMixwFBVV95cUxOR0xUS3dweEVSazd0Ym5ueVdxNGhtMDRWTjF1Q05DZVF1MkRWYzdCVVk5MzJUdFZuZjNXd2dPODdla0s4RjZ2aEhucndaN1pzUm1TWWxoMkd5c2lBcnRRcVNGWm5HazNrelNnNm94WEJDYTlYemJXVHBVZHFFUFIycUlSOUV1N1c4NDVvYkRUNVpkalJIelpQb1BYMy1BNWU5NWV5UmkzNEZuWWh2UjR2TEFjaE5tRjNmNjRHMmZXVWlQc0xpUllR?oc=5", "source": "Ontario Construction News", "date": "Wed, 09 Sep 2026 07:00:00 GMT"}], "at": "2026-12-14T07:31:50.295945+00:00"}}
ROOT = Path(__file__).resolve().parent
DB = Path(os.getenv('BIDSIGHT_DB', ROOT/'demo.sqlite'))
KEYFILE = DB.with_suffix('.key')
if not KEYFILE.exists():
    KEYFILE.write_bytes(Fernet.generate_key())
vault = Fernet(KEYFILE.read_bytes())


def decode(record):
    return json.loads(vault.decrypt(record))


MODEL = 'deepseek-flash'
MINER_RATE = 7
VALIDATOR_RATE = 1
RESERVE_RATE = 2
SPLIT_TOTAL = 10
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
    initial.execute('create table if not exists accounts(uid integer primary key,token text unique,balance integer,earned integer default 0,validator_earned integer default 0)')
    initial.execute('create table if not exists ledger(entry text primary key,uid integer,kind text,amount integer,at text)')
    initial.execute('create table if not exists orders(buyer integer,task text,miner integer,hs text,price integer,share integer,reserve integer,validator_share integer,at text,primary key(buyer,task,miner,hs))')
    columns=[row[1] for row in initial.execute('pragma table_info(orders)')]
    if 'key' not in columns:
        initial.execute('alter table orders add column key text')
        initial.execute('create unique index orders_key on orders(buyer,key)')
        for identifier,body in initial.execute('select id,body from projects').fetchall():
            for entry in decode(body)['entries']:
                for item in entry['predictions']:
                    initial.execute('update orders set key=? where task=? and miner=? and hs=? and key is null',
                                    (lead_key(identifier,entry['uid'],item['hs'],entry['salt']),identifier,entry['uid'],item['hs']))
    columns=[row[1] for row in initial.execute('pragma table_info(orders)')]
    if 'validator_share' not in columns:
        initial.execute('alter table orders add column validator_share integer default 0')
        initial.execute('update orders set validator_share=share//7 where validator_share=0')
        initial.execute('update orders set share=price*7//10, reserve=price-price*7//10-share//7 where reserve+validator_share!=price')
    initial.execute('create table if not exists validators(name text primary key,seed blob)')
    for node in STAKES:
        initial.execute('insert or ignore into validators values (?,?)',(node,vault.encrypt(os.urandom(32))))
    keys = {name:Ed25519PrivateKey.from_private_bytes(vault.decrypt(seed))
            for name,seed in initial.execute('select name,seed from validators')}
    if not initial.execute('select count(*) from projects').fetchone()[0]:
        for keyword in ('HVAC','Elevator','Electrical','Valve','Steel','Pump','Transformer','Roofing','Refrigeration'):
            awards(keyword)
        for index in range(len(PROJECTS)):
            sample = create_task(1001+index,index,keys)
            if index>=2:
                award(sample)
            save(initial,sample)
    for uid in range(100,103):
        initial.execute('insert or ignore into accounts(uid,token,balance) values(?,?,500)',(uid,f'validator-{uid}'))


    for uid in range(100,103):
        initial.execute("insert or ignore into accounts(uid,token,balance) values(?,?,500)",(uid,'validator-'+str(uid)))
    initial.execute("insert or ignore into accounts(uid,token,balance) values(100,'demo',500)")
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


def economy(connection, uid, purchases):
    ledger=[]
    rows=connection.execute('select task,miner,hs,price,share,reserve,validator_share,at,key,buyer from orders order by at desc').fetchall()
    for identifier,miner,hs,cost,share,reserve,validator_share,at,key,buyer in rows:
        result=None
        try:
            task=get_task(connection,identifier)
            result=next((item for item in task.get('results',[]) if item['uid']==miner),None)
        except HTTPException:
            pass
        hit=None
        if result:
            line=next((line for line in result['lines'] if line['hs']==hs),None)
            hit=line['hit'] if line else None
        ledger.append(dict(key=key,task=identifier,miner=miner,hs=hs,buyer=buyer,
                           price=cost,share=share,reserve=reserve,validatorShare=validator_share,at=at,hit=hit))
    income=sum(row['share'] for row in ledger if row['miner']==uid)
    spend=sum(row['price'] for row in ledger if row['buyer']==uid)
    hits=[row for row in ledger if row['hit'] is not None]
    validator_income=sum(row['validatorShare'] for row in ledger)
    return dict(
        ledger=ledger,
        buyerSpend=spend,
        buyerValue=sum(row['price'] for row in ledger if row['buyer']==uid and row['hit']),
        buyerLoss=sum(row['price'] for row in ledger if row['buyer']==uid and row['hit'] is False),
        minerIncome=income,
        validatorIncome=validator_income,
        reserve=sum(row['reserve'] for row in ledger),
        volume=sum(row['price'] for row in ledger),
        settledOrders=len(hits),
        winningOrders=sum(1 for row in hits if row['hit']),
        losingOrders=sum(1 for row in hits if not row['hit']),
        priceTiers={'high':20,'standard':10,'split':[MINER_RATE,VALIDATOR_RATE,RESERVE_RATE]})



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
        miner_share=cost*MINER_RATE//SPLIT_TOTAL
        validator_share=cost*VALIDATOR_RATE//SPLIT_TOTAL
        reserve_share=cost-miner_share-validator_share
        at=now().isoformat()
        order=(key,buyer,identifier,miner,hs,cost,miner_share,reserve_share,validator_share,at)
        inserted=connection.execute('insert or ignore into orders(key,buyer,task,miner,hs,price,share,reserve,validator_share,at) values(?,?,?,?,?,?,?,?,?,?)',order)
        if inserted.rowcount:
            updated=connection.execute('update accounts set balance=balance-? where uid=? and balance>=?',(cost,buyer,cost))
            require(updated.rowcount==1,'积分不足')
            connection.execute('update accounts set balance=balance+?, earned=earned+? where uid=?',(miner_share,miner_share,miner))
            for node in STAKES:
                node_share=validator_share if node=='V01' else 0
                connection.execute('update accounts set balance=balance+?, validator_earned=validator_earned+? where uid=?',
                                   (node_share,node_share,100+list(STAKES).index(node)))
            entries=[(key+':buyer',buyer,'buyer',-cost,at),(key+':miner',miner,'miner',miner_share,at),
                     (key+':reserve',100,'reserve',reserve_share,at)]
            for index,node in enumerate(STAKES):
                node_share=validator_share if node=='V01' else 0
                entries.append((key+':'+node,100+index,'validator',node_share,at))
            connection.executemany('insert into ledger values(?,?,?,?,?)',entries)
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
        account=connection.execute('select balance,earned,validator_earned from accounts where uid=?',(uid,)).fetchone()
        balance=account[0]
        flow=economy(connection,uid,purchases)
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
                miners=miners, orders=purchases, leads=leads, balance=balance, income=flow['minerIncome'],flow=flow,uid=uid,tiers=TIERS,model=MODEL,
                earned=account[1], validatorEarned=account[2],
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
    require(keyword in ('HVAC','Elevator','Electrical','Valve','Steel','Pump','Transformer','Roofing','Refrigeration'),'未知品类')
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
