1. every day at 03:00 EventBridge starts the collect job.
2. the job reads the Riot API key from SSM Parameter Store. the key is never in
   the code, the image or the repository.
3. it asks Riot for Diamond IV to Master players, their new ranked games and the
   timelines, and keeps the state of every finished game at minute 10.
4. games and a run report are saved to S3 as parquet, one folder per day.
5. at 03:30 the train job reads all games, 6. trains the three models and saves
   them to S3, replacing the old ones only if they are not worse.
7. this app runs on ECS Fargate and loads the newest model from S3 every hour,
   8. and answers you through a load balancer with a fixed address.

on every push GitHub Actions runs the tests, applies terraform and pushes new
images to ECR. CloudWatch keeps the logs and raises an alarm when a job fails.
