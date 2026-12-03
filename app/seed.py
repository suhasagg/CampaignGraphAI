from app.models import GraphImport, GraphNode, GraphEdge

# Synthetic aggregated evidence. No real customer records or causal studies.
def demo_graph():
    rows = [
        ('loyal','Audience','Loyal customers','Repeat buyers with prior engagement. Email eligible by demo assumption.'),
        ('new','Audience','New customers','Recently acquired shoppers; discovery-oriented creative.'),
        ('dormant','Audience','Dormant customers','Previously engaged customers with lower response and higher fatigue sensitivity.'),
        ('email','Channel','Email','Owned channel, low contact cost; consent required.'),
        ('search','Channel','Paid search','High-intent demand capture; diminishing returns as spend rises.'),
        ('social','Channel','Paid social','Discovery channel, creative and frequency sensitivity.'),
        ('spring','Campaign','Spring loyalty campaign','Synthetic history: email and search loyalty campaign.'),
        ('launch','Campaign','New product launch','Synthetic history: social discovery and paid search campaign.'),
        ('winback','Campaign','Win-back campaign','Synthetic history: dormant segment and email offer.'),
        ('offer','Creative','Promotional offer','Synthetic assumption: offer creative increases conversion response.'),
        ('story','Creative','Brand story','Synthetic assumption: storytelling modestly increases discovery.'),
        ('standard','Creative','Standard creative','Reference creative, no assumed multiplier.'),
        ('email_first','Journey','Email-first journey','Synthetic assumption: early owned-channel touch improves response for loyal customers.'),
        ('social_first','Journey','Social-first journey','Synthetic assumption: social discovery improves response for new audiences.'),
        ('exp1','Experiment','Illustrative holdout design','Synthetic example, not measured results: randomized holdout required for causal lift.'),
        ('consent','Policy','Marketing consent','No campaign activation; verify consent and suppression before execution.'),
        ('fatigue','Policy','Frequency guardrail','Demo policy: proposed frequency must be at most 5 touches; dormant at most 3.'),
        ('revenue','Metric','Incremental contribution','Revenue less media spending, excluding other operating costs.'),
    ]
    links=[('spring','loyal','TARGETS'),('spring','email','USES'),('spring','search','USES'),('spring','offer','USES'),('spring','email_first','USES'),('spring','exp1','TESTED_IN'),('launch','new','TARGETS'),('launch','social','USES'),('launch','search','USES'),('launch','story','USES'),('launch','social_first','USES'),('winback','dormant','TARGETS'),('winback','email','USES'),('winback','offer','USES'),('email','consent','RESTRICTED_BY'),('social','fatigue','RESTRICTED_BY'),('dormant','fatigue','RESTRICTED_BY'),('loyal','fatigue','RESTRICTED_BY'),('search','revenue','MEASURED_BY'),('email','revenue','MEASURED_BY'),('social','revenue','MEASURED_BY'),('exp1','revenue','SUPPORTS')]
    return GraphImport(nodes=[GraphNode(id=i,kind=k,label=l,text=t,source='synthetic-demo:v1/'+i) for i,k,l,t in rows],edges=[GraphEdge(src=a,dst=b,relation=r) for a,b,r in links])
