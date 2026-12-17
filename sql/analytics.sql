-- EnrollIQ synthetic CRM. Dates use the fixed December 2025 snapshot.
-- 1. Monthly cash by enrolment month
SELECT substr(conversion,1,7) AS month, SUM(paid) AS revenue
FROM leads WHERE conversion IS NOT NULL GROUP BY month ORDER BY month;

-- 2. Paid conversion by enquiry cohort
SELECT substr(enquiry,1,7) AS month, COUNT(*) AS leads,
       100.0*AVG(CASE WHEN paid>0 THEN 1 ELSE 0 END) AS conversion_pct
FROM leads GROUP BY month ORDER BY month;

-- 3. Course collections and discounts
SELECT course, SUM(paid) AS revenue, SUM(price*discount/100.0) AS concessions
FROM leads WHERE stage='Enrolled' GROUP BY course ORDER BY revenue DESC;

-- 4. Rep scorecard
SELECT rep, COUNT(*) AS inquiries, SUM(paid>0) AS wins, SUM(paid) AS revenue,
       AVG(CASE WHEN paid>0 THEN julianday(conversion)-julianday(enquiry) END) AS days_to_win
FROM leads GROUP BY rep;

-- 5. One target per rep and month
WITH actual AS (
 SELECT rep, substr(conversion,1,7) AS month, SUM(paid) AS cash
 FROM leads WHERE conversion IS NOT NULL GROUP BY rep, month
)
SELECT t.month,t.rep,t.target,COALESCE(a.cash,0) AS actual,
       100.0*COALESCE(a.cash,0)/NULLIF(t.target,0) AS attainment_pct
FROM targets t LEFT JOIN actual a USING(rep,month) ORDER BY t.month,t.rep;

-- 6. Duplicate groups before cleaning
SELECT id,COUNT(*) AS copies FROM raw GROUP BY id HAVING COUNT(*)>1;

-- 7. Acquisition effectiveness
SELECT source, COUNT(*) AS leads,100.0*AVG(paid>0) AS conversion_pct,
       SUM(paid) AS cash,AVG(paid) AS revenue_per_lead FROM leads GROUP BY source;

-- 8. Open leads overdue at snapshot
SELECT id,customer,rep,stage,COALESCE(follow_up,contact,enquiry) AS last_activity
FROM leads WHERE overdue=1 ORDER BY last_activity;

-- 9. Growth including zero months
WITH monthly AS (
 SELECT m.month, COALESCE(SUM(l.paid),0) AS cash
 FROM (SELECT DISTINCT month FROM targets) m
 LEFT JOIN leads l ON substr(l.conversion,1,7)=m.month GROUP BY m.month
), previous AS (
 SELECT *,LAG(cash) OVER (ORDER BY month) AS prior FROM monthly
)
SELECT month,cash,100.0*(cash-prior)/NULLIF(prior,0) AS growth_pct FROM previous ORDER BY month;

-- 10. Cash-based gross margin
SELECT course,SUM(paid-cost) AS profit,100.0*SUM(paid-cost)/NULLIF(SUM(paid),0) AS margin_pct
FROM leads WHERE stage='Enrolled' GROUP BY course;

-- 11. Loss concentration
SELECT reached,reason,COUNT(*) AS lost FROM leads WHERE stage='Lost'
GROUP BY reached,reason ORDER BY lost DESC;

-- 12. Validation workload
SELECT issue,action,COUNT(DISTINCT raw_row) AS affected_rows FROM issues GROUP BY issue,action;
