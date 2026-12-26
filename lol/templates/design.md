1. every day at 03:00 EventBridge starts the collect job.
2. the job reads the Riot API key from SSM Parameter Store.
3. it asks Riot for Diamond IV to Master players, their new ranked games and the
   timelines, and keeps the state of every finished game at minute 10.
4. games and a run report are saved to S3 as parquet, one folder per day.
5. at 03:30 the train job reads all games from S3.
6. it trains the three models and saves them to S3, replacing the old ones only
   if they are not worse.
7. this app runs on ECS Fargate and loads the newest model from S3 every hour.
8. you reach it over HTTPS through Cloudflare and the load balancer.

after every push to main GitHub Actions runs the tests, builds the images, pushes
them to ECR and applies terraform. CloudWatch keeps the logs and raises an alarm
when a job fails.
