# Investment Fund Management System

A microservices-based investment fund management system developed using Python and Flask, with Docker containerization, Kubernetes orchestration and Ethereum smart contract voting.

## Architecture

The system consists of three microservices with REST APIs:

- **Authentication Service** – User registration, authentication, account management and JWT-based authorization.
- **Employee Service** – Asset search and submission of buy and sell orders.
- **Director Service** – Order approval and rejection, investment fund reporting and blockchain-based voting.

MySQL stores user accounts, MongoDB manages investment fund data, and Redis stores pending orders shared between services.

The Kubernetes deployment includes three replicas of the Employee Service, persistent database storage, service discovery, ConfigMaps and Secrets.

## Key Features

- Microservices architecture with REST APIs
- JWT authentication and role-based access control
- Shared order management using Redis
- Docker containerization and Kubernetes orchestration
- Ethereum smart contracts for majority-vote order approval
- Authorized voting with duplicate-vote prevention
- Background monitoring of smart contract voting results

## Technologies

| Category | Technologies |
|---|---|
| Backend | Python, Flask |
| Data Storage | MySQL, MongoDB, Redis |
| Containerization | Docker, Docker Compose |
| Orchestration | Kubernetes |
| Blockchain | Ethereum, Solidity, Web3.py, Ganache |
| Authentication | JWT |

## Project Structure

```text
authentication/          Authentication service
employee/                Employee service
director/                Director service
kubernetes/              Kubernetes deployment manifests
solidity/                Smart contract source and compiled artifacts
tests/                   Automated test suite
docker-compose.yaml      Local service configuration
```

## Running the Project

### Prerequisites

- Docker
- Kubernetes cluster
- kubectl

### Build Docker Images

```bash
docker build -f authentication.dockerfile -t iep-authentication:1.0 .
docker build -f employee.dockerfile -t iep-employee:1.0 .
docker build -f director.dockerfile -t iep-director:2.0 .
```

### Deploy to Kubernetes

Ensure that the Docker images are accessible to the Kubernetes cluster.

```bash
kubectl apply -f kubernetes/
kubectl wait --for=condition=Ready pods --all --timeout=180s
kubectl get pods
kubectl get services
```

### Service Ports

| Service | Port |
|---|---|
| Authentication | 5000 |
| Employee | 5001 |
| Director | 5002 |
| Ganache | 8545 |

### Remove the Deployment

```bash
kubectl delete -f kubernetes/
```

## Testing

The project includes an automated test suite covering authentication, order management, reporting and blockchain-based voting.

### Install Test Dependencies

```bash
pip install -r tests/requirements.txt
pip install -r tests/requirements-pytest.txt
```

### Run Tests

With the services running and accessible on the specified local ports, execute:

```bash
pytest tests/test_grader.py --type all --authentication-url http://127.0.0.1:5000 --jwt-secret JWT_SECRET_KEY --roles-field role --employee-role employee --director-role director --with-authentication --employee-url http://127.0.0.1:5001 --director-url http://127.0.0.1:5002 --with-blockchain --provider-url http://127.0.0.1:8545 --wait-for-services
```

## Academic Context

Developed as an academic project at the University of Belgrade, School of Electrical Engineering, in 2026.
