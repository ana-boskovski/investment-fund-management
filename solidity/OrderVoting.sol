pragma solidity ^0.8.18;

contract OrderVoting {
    mapping(address => bool) public allowedVoters;
    mapping(address => bool) public voted;

    uint256 public approvals;
    uint256 public rejections;
    uint256 public majority;
    bool public finished;

    event Vote(address indexed voter, bool approved);

    constructor(address[] memory voters) {
        require(voters.length > 0, "Voters required.");
        require(voters.length % 2 == 1, "Odd number of voters required.");

        majority = voters.length / 2 + 1;

        for (uint256 i = 0; i < voters.length; i++) {
            require(voters[i] != address(0), "Invalid address.");
            require(!allowedVoters[voters[i]], "Invalid address.");

            allowedVoters[voters[i]] = true;
        }
    }

    modifier canVote() {
    require(!finished, "Voting ended.");
    require(allowedVoters[msg.sender], "Invalid address.");
    require(!voted[msg.sender], "Already voted.");
    _;
}

    function approve() external canVote {
        voted[msg.sender] = true;
        approvals += 1;

        if (approvals >= majority) {
            finished = true;
        }

        emit Vote(msg.sender, true);
    }

    function reject() external canVote {
        voted[msg.sender] = true;
        rejections += 1;

        if (rejections >= majority) {
            finished = true;
        }

        emit Vote(msg.sender, false);
    }

    function getResult() external view returns (bool decided, bool approved) {
        if (approvals >= majority) {
            return (true, true);
        }

        if (rejections >= majority) {
            return (true, false);
        }

        return (false, false);
    }
}