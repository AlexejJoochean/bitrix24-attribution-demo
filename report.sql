-- SQLite teaching model. Amounts are integer kopecks in one currency (BYN).
-- The cohort is defined by the lead's first recorded date and campaign.
WITH spend AS (
  SELECT day, account, campaign, SUM(cost) AS cost
  FROM ads WHERE day BETWEEN :first AND :last
  GROUP BY day, account, campaign
), cash AS (
  SELECT deal, SUM(amount) AS net
  FROM ledger WHERE day <= :asof GROUP BY deal
), per_lead AS (
  SELECT l.id, l.day, l.account, l.campaign,
         COUNT(d.id) AS deals, COALESCE(SUM(c.net),0) AS net
  FROM leads l
  LEFT JOIN deals d ON d.lead=l.id AND d.day<=:asof
  LEFT JOIN cash c ON c.deal=d.id
  WHERE l.day BETWEEN :first AND :last
  GROUP BY l.id,l.day,l.account,l.campaign
), crm AS (
  SELECT day, account, campaign, COUNT(*) AS leads, SUM(deals) AS deals, SUM(net) AS net
  FROM per_lead GROUP BY day,account,campaign
), keys AS (
  SELECT day,account,campaign FROM spend
  UNION SELECT day,account,campaign FROM crm
)
SELECT k.day,k.account,k.campaign,s.cost,COALESCE(c.leads,0) AS leads,
       COALESCE(c.deals,0) AS deals,COALESCE(c.net,0) AS net
FROM keys k
LEFT JOIN spend s USING(day,account,campaign)
LEFT JOIN crm c USING(day,account,campaign)
ORDER BY k.day,k.account,k.campaign;
